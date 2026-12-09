/** 7.9 Phone App — public exports for App.tsx (M0+) and L10 mounts. */

import './phone.css';

export { PhoneApp } from './PhoneApp';
export type { PhoneAppProps } from './PhoneApp';
export { PhoneErrorBoundary } from './ErrorBoundary';
export type { CreateMap, MapApi } from './mapTypes';
export { PINNED_PRESET_ID, WEBGL2_FALLBACK } from './types';
export {
  leadOutcomeLine,
  feedInfoLine,
  fmtQueueM,
  fmtDetectLatency,
  encodeJamId,
} from './format';
export { buildCard } from './incident/cardCopy';
export { isTram, judgeVehicle, stalledMemberIds } from './vehicleState';
export { useClock } from './useClock';
