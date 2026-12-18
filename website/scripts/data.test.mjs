import {test} from 'node:test'; import assert from 'node:assert/strict'; import {validate} from './validate-data.mjs';
test('frozen data preserves all design cells and missing outcomes',()=>{const r=validate();assert.deepEqual({cells:r.cells,outcomes:r.outcomes},{cells:140,outcomes:125});assert.ok(r.community>=4)});
