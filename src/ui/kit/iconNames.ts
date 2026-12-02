// アイコンの名前の一覧（Icons.tsx の絵と同じ順）
export const KIT_ICON_NAMES = ['crown', 'star', 'starOff', 'check', 'pencil', 'flag', 'lock', 'bulb', 'pin', 'calendar', 'globe', 'heart', 'sparkles', 'close', 'chevronRight', 'chevronLeft', 'chevronUp', 'chevronDown', 'cloche', 'alert'] as const
export type KitIconName = (typeof KIT_ICON_NAMES)[number]
