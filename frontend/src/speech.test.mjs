import assert from 'node:assert/strict'
import test from 'node:test'
import { createSpokenFeedback, EMPTY_RECOVERY_MESSAGE } from './speech.ts'

test('all preserved results speak each concept before the empty recovery message', () => {
  const speech = createSpokenFeedback({
    feedback: 'All the ideas came through.',
    missing: [],
    concepts: [
      { status: 'preserved', concept: 'Database normalization', explanation: 'The idea came through.' },
      { status: 'preserved', concept: 'Data redundancy', explanation: 'Duplicates are reduced.' },
    ],
  })

  assert.equal(speech, 'All the ideas came through. Preserved: Database normalization. The idea came through. Preserved: Data redundancy. Duplicates are reduced. ' + EMPTY_RECOVERY_MESSAGE)
})

test('partial results speak classified concepts without the empty recovery message', () => {
  const speech = createSpokenFeedback({
    feedback: 'Some ideas made it across.',
    missing: ['Data redundancy'],
    concepts: [
      { status: 'preserved', concept: 'Database normalization', explanation: 'The idea came through.' },
      { status: 'missing', concept: 'Data redundancy', explanation: 'Repeated data was not mentioned.' },
      { status: 'partially_preserved', concept: 'Update anomalies', explanation: 'The risk was unclear.' },
    ],
  })

  assert.match(speech, /Preserved: Database normalization\. The idea came through\./)
  assert.match(speech, /Missing: Data redundancy\. Repeated data was not mentioned\./)
  assert.match(speech, /Partially preserved: Update anomalies\. The risk was unclear\./)
  assert.ok(!speech.includes(EMPTY_RECOVERY_MESSAGE))
})
