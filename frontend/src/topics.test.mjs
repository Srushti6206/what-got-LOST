import assert from 'node:assert/strict'
import test from 'node:test'
import { analyzePayload, retryPayload, SUPPORTED_TOPICS } from './topics.ts'

test('only normalization and ACID topics are offered with their suggested prompts', () => {
  assert.deepEqual(SUPPORTED_TOPICS.map(topic => topic.id), ['normalization', 'acid_properties'])
  assert.equal(SUPPORTED_TOPICS[0].question, 'Explain how database normalization organizes data and reduces redundancy.')
  assert.equal(SUPPORTED_TOPICS[1].question, 'Explain the four ACID properties and why they matter in database transactions.')
})

test('analysis payload carries the selected topic and both explanations', () => {
  assert.deepEqual(analyzePayload('acid_properties', 'Hinglish answer', 'English answer'), {
    topic: 'acid_properties',
    hinglish: 'Hinglish answer',
    english: 'English answer',
  })
})

test('retry payload carries topic context with optional answer', () => {
  assert.deepEqual(retryPayload('acid_properties', 'atomicity', 'Original context'), {
    topic: 'acid_properties', concept_key: 'atomicity', original_hinglish: 'Original context',
  })
  assert.deepEqual(retryPayload('acid_properties', 'atomicity', 'Original context', 'My explanation'), {
    topic: 'acid_properties', concept_key: 'atomicity', original_hinglish: 'Original context', retry_answer: 'My explanation',
  })
})
