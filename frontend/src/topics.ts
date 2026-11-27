export type TopicId = 'normalization' | 'acid_properties'

export type SupportedTopic = {
  id: TopicId
  name: string
  question: string
  description: string
}

export const SUPPORTED_TOPICS: SupportedTopic[] = [
  {
    id: 'normalization',
    name: 'Database Normalization',
    question: 'Explain how database normalization organizes data and reduces redundancy.',
    description: 'Practice explaining how normalization structures data and reduces repeated information.',
  },
  {
    id: 'acid_properties',
    name: 'ACID Properties',
    question: 'Explain the four ACID properties and why they matter in database transactions.',
    description: 'Practice the transaction properties that help databases remain reliable.',
  },
]

export function analyzePayload(topic: TopicId, hinglish: string, english: string) {
  return { topic, hinglish, english }
}

export function retryPayload(topic: TopicId, conceptKey: string, originalHinglish: string, retryAnswer?: string) {
  return {
    topic,
    concept_key: conceptKey,
    original_hinglish: originalHinglish,
    ...(retryAnswer === undefined ? {} : { retry_answer: retryAnswer }),
  }
}
