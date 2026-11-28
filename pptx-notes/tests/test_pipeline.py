import asyncio
import struct
import zlib
from pathlib import Path

import httpx
from pptx import Presentation
from pptx.util import Inches

from pipeline.config import Settings
from pipeline.extract import Usage, extract_chunk, split_chunks, tokenizer
from pipeline.fingerprint import sha256, text_fingerprint
from pipeline.parser import parse_pptx


def make_deck(path: Path, texts: list[str]) -> bytes:
    ppt = Presentation()
    for i, value in enumerate(texts):
        slide = ppt.slides.add_slide(ppt.slide_layouts[1])
        slide.shapes.title.text = f"主题 {i + 1}"
        slide.placeholders[1].text = value
    ppt.save(path)
    return path.read_bytes()


def test_hashes_reuse_text_after_full_width_and_spacing_changes() -> None:
    assert sha256(b"a") != sha256(b"b")
    assert text_fingerprint([("Ａ", "a b", "")]) == text_fingerprint([("A", "ab", "")])
    assert text_fingerprint([("Ａ", "a b", "")]) != text_fingerprint([("Ａ", "a c", "")])
    assert text_fingerprint([("", " ", "")]) is None


def png() -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\0\xff\0\0")) + chunk(b"IEND", b""))


def test_parser_preserves_tables_notes_and_untitled_text_and_reuses_images(tmp_path: Path) -> None:
    image = tmp_path / "one.png"
    image.write_bytes(png())
    source = tmp_path / "slides.pptx"
    ppt = Presentation()
    for text in ("有效正文\n第 3 页", "第二页内容"):
        slide = ppt.slides.add_slide(ppt.slide_layouts[6])
        slide.shapes.add_textbox(Inches(1), Inches(1), Inches(2), Inches(1)).text = text
        frame = slide.notes_slide.notes_text_frame
        assert frame is not None
        frame.text = "讲解备注"
        table = slide.shapes.add_table(1, 2, Inches(1), Inches(3), Inches(3), Inches(1)).table
        table.cell(0, 0).text = "定义"
        table.cell(0, 1).text = "说明"
        slide.shapes.add_picture(str(image), Inches(1), Inches(5))
    transition = ppt.slides.add_slide(ppt.slide_layouts[1])
    transition.shapes.title.text = "目录"
    transition.placeholders[1].text = "第一部分\n第二部分"
    ppt.save(source)
    folder = tmp_path / "parsed-output"
    parsed = parse_pptx(source, folder, Settings())
    assert parsed[0].title == "" and "有效正文" in parsed[0].body_text
    assert "第 3 页" not in parsed[0].body_text and "定义 | 说明" in parsed[0].body_text
    assert parsed[0].notes == "讲解备注"
    assert parsed[0].image_keys == parsed[1].image_keys
    assert len(list((folder / "img").iterdir())) == 1
    assert (folder / "parsed" / "1.json").is_file()
    assert parsed[-1].source() == ""


def test_paragraph_and_long_unicode_splits_stay_within_budget() -> None:
    text = "第一段很短\n\n" + "第二段没有结束符😀" * 180
    chunks = split_chunks(text, 72, "cl100k_base")
    encoder = tokenizer("cl100k_base")
    assert len(chunks) > 2
    assert all(len(encoder.encode_ordinary(chunk)) <= 72 for chunk in chunks)
    assert "".join(chunks) == text


def test_schema_repair_retries_and_counts_first_pass_separately() -> None:
    prompts = []
    def reply(request: httpx.Request) -> httpx.Response:
        import json
        prompts.append(json.loads(request.content)["messages"][0]["content"])
        score = 4 if len(prompts) == 1 else 2
        output = {"slide": 1, "topic": "测试", "points": [
            {"type": "定义", "text": "来自课件", "terms": [], "importance": score}]}
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(output)}}],
                                         "usage": {"prompt_tokens": 10, "completion_tokens": 5}})

    async def run() -> None:
        usage = Usage()
        async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
            result = await extract_chunk(client, Settings(extract_api_url="http://model.test/v1/chat/completions"),
                                         "来自课件", usage)
        assert result.points[0].importance == 2
        assert usage.requests == 2 and usage.first_attempts == 1 and usage.first_passed == 0
        assert usage.input_tokens == 20 and usage.output_tokens == 10

    asyncio.run(run())
    assert "上一次输出未通过校验" in prompts[1]
