"""Execute the installed upstream package; only external model I/O is mocked."""
import asyncio
import json

import pytest

from backend.app.models.workspace import ModelConfig
from backend.app.services import openmaic_runtime as runtime, teaching_planner as teaching, workspace_ai as ai
from tests.test_teaching_planner import module, outline

CONFIG = ModelConfig(api_key='test-private-key-never-pass-to-node', api_url='https://example.com/v1', model='test-model')


@pytest.mark.parametrize('case', ['forward', 'cycle', 'foreign', 'duplicate', 'missing'])
def test_upstream_runtime_and_deeptutor_order_preserve_strict_source_graph(case, monkeypatch):
    calls = []

    async def model(task, sources, schema, config, **kwargs):
        calls.append(task)
        assert schema.__name__ == 'OpenMAICCurriculum'
        assert 'UPSTREAM TEACHING SYSTEM' in task and 'Clear Purpose' in task
        assert config.api_key == CONFIG.api_key and CONFIG.api_key not in task
        modules = [module('second', [1], ['first']), module('first', [0])]
        if case == 'cycle':
            modules[1]['prerequisites'] = ['second']
        elif case == 'foreign':
            modules[1]['prerequisites'] = ['absent']
        elif case == 'duplicate':
            modules[0]['source_indexes'] = [0, 1]
        elif case == 'missing':
            modules = [module('first', [0])]
        return dict(outlines=[outline(m) for m in modules])

    monkeypatch.setattr(ai, 'call_json', model)
    sources = [dict(fragment_index=i, excerpt='A source concept') for i in range(2)]
    if case == 'forward':
        result = asyncio.run(teaching.plan(dict(name='Test', goal='Learn'), sources, CONFIG, []))
        assert [m['id'] for m in result['modules']] == ['first', 'second']
        assert [m['source_indexes'] for m in result['modules']] == [[0], [1]]
    else:
        with pytest.raises(ai.ModelUnavailable):
            asyncio.run(teaching.plan(dict(name='Test', goal='Learn'), sources, CONFIG, []))
    assert len(calls) == 1


def test_worker_has_no_credentials_and_is_reaped_when_cancelled(monkeypatch):
    original = asyncio.create_subprocess_exec
    processes, environments, writes = [], [], []

    async def spawn(*args, **kwargs):
        environments.append(kwargs['env'])
        process = await original(*args, **kwargs)
        processes.append(process)
        real_write = process.stdin.write

        def write(data):
            writes.append(data.decode())
            real_write(data)
        process.stdin.write = write
        return process

    async def exercise():
        entered = asyncio.Event()

        async def model(*args, **kwargs):
            entered.set()
            await asyncio.Event().wait()

        monkeypatch.setattr(ai, 'call_json', model)
        task = asyncio.create_task(runtime.plan_curriculum('Teach definitions', [], CONFIG))
        await asyncio.wait_for(entered.wait(), timeout=10)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    monkeypatch.setenv('UPSTREAM_TEST_SECRET', 'private-environment-value')
    monkeypatch.setattr(asyncio, 'create_subprocess_exec', spawn)
    asyncio.run(exercise())
    assert processes and all(p.returncode is not None for p in processes)
    assert all(set(env) == {'PATH', 'LANG'} for env in environments)
    assert CONFIG.api_key not in json.dumps(writes)
    assert 'private-environment-value' not in json.dumps(environments)


def test_missing_install_and_oversize_input_fail_before_model_request(monkeypatch, tmp_path):
    async def never(*args, **kwargs):
        raise AssertionError('Must not spend a model request')
    monkeypatch.setattr(ai, 'call_json', never)
    monkeypatch.setattr(runtime, 'BRIDGE', tmp_path)
    with pytest.raises(ai.ModelUnavailable, match='尚未安装'):
        asyncio.run(runtime.plan_curriculum('Teach', [], CONFIG))
    with pytest.raises(ai.ModelUnavailable, match='截断'):
        asyncio.run(runtime.plan_curriculum('Teach', [dict(text='x' * 50_001)], CONFIG))
