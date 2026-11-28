// MIT upstream runtime; see third_party/teaching/NOTICE.md. No credentials here.
import { createInterface } from 'node:readline';
import { generateSceneOutlinesFromRequirements } from '@openmaic/generation';

const engine = { name: '@openmaic/generation', version: '0.3.32', operation: 'generateSceneOutlinesFromRequirements' };
globalThis.fetch = async () => { throw new Error('Network disabled in teaching worker'); };
const send = value => process.stdout.write(JSON.stringify(value) + '\n');
if (process.argv.includes('--check')) {
  send({ type: 'ready', engine });
} else {
  const lines = createInterface({ input: process.stdin, crlfDelay: Infinity });
  const iterator = lines[Symbol.asyncIterator]();
  try {
    const initial = await iterator.next();
    const input = JSON.parse(initial.value);
    if (input.operation !== 'curriculum') throw new Error('Unsupported operation');
    const result = await generateSceneOutlinesFromRequirements(
      { requirement: input.requirement }, input.sourceText, [],
      async (system, user) => {
        send({ type: 'model_request', system, user });
        const next = await iterator.next();
        if (next.done) throw new Error('Model callback closed');
        const reply = JSON.parse(next.value);
        if (reply.type !== 'model_response') throw new Error('Invalid callback');
        return JSON.stringify(reply.value);
      },
      { visionEnabled: false, imageGenerationEnabled: false, videoGenerationEnabled: false },
    );
    if (!result.success || !result.data?.outlines?.length) throw new Error('Invalid outline output');
    send({ type: 'result', value: result.data, engine });
  } catch {
    // Do not reflect source content, provider text or host environment in errors.
    send({ type: 'error', code: 'generation_failed' });
    process.exitCode = 1;
  } finally {
    lines.close();
  }
}
