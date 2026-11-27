export type SpeechConceptStatus = 'preserved' | 'missing' | 'not_introduced' | 'added_in_english' | 'partially_preserved' | 'distorted'

export type SpeechConcept = {
  concept: string
  status: SpeechConceptStatus
  explanation: string
}

export type SpeechAnalysis = {
  feedback: string
  missing: string[]
  concepts?: SpeechConcept[]
}

export const EMPTY_RECOVERY_MESSAGE = "You've covered all the ideas! There's nothing to recover. Try adding a practical example to make your explanation stronger."

const statusLabels: Record<SpeechConceptStatus, string> = {
  preserved: 'Preserved',
  missing: 'Missing',
  not_introduced: 'Not introduced',
  added_in_english: 'Added in English',
  partially_preserved: 'Partially preserved',
  distorted: 'Distorted',
}

export function createSpokenFeedback(analysis: SpeechAnalysis): string {
  const conceptDetails = (analysis.concepts ?? []).map(item =>
    `${statusLabels[item.status]}: ${item.concept}. ${item.explanation}`,
  )
  const fullyCovered = analysis.concepts
    ? analysis.concepts.length > 0 && analysis.concepts.every(item => item.status === 'preserved' || item.status === 'added_in_english')
    : analysis.missing.length === 0

  return [analysis.feedback, ...conceptDetails, ...(fullyCovered ? [EMPTY_RECOVERY_MESSAGE] : [])].join(' ')
}
