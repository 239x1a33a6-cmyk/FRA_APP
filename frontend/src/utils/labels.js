// Turns database codes into words for people. Codes without an entry are tidied up.
export const STAGE_LABELS = {
    GRAM_SABHA: 'Gram Sabha', FRC_VERIFICATION: 'FRC Verification',
    GRAM_SABHA_DECISION: 'Gram Sabha Decision', SDLC_REVIEW: 'SDLC Review',
    DLC_REVIEW: 'DLC Review', COMPLETED: 'Completed'
}

const SHORT_FORMS = ['IFR', 'CR', 'CFR', 'FRC', 'SDLC', 'DLC', 'ST', 'SC', 'OBC', 'AI']

export const toLabel = (code = '') => STAGE_LABELS[code] || code
    .split('_')
    .map(word => (SHORT_FORMS.includes(word) ? word : word.charAt(0) + word.slice(1).toLowerCase()))
    .join(' ')
