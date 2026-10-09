export const VAD_CONFIG = {
  /**
   * A chunk is an energy drop event when its mean RMS is below this fraction
   * of the session mean RMS.
   */
  ENERGY_DROP_THRESHOLD_RATIO: 0.6,
} as const;
