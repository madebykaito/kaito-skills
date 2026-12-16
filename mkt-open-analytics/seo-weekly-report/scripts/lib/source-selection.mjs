export function assertRawPeriod(name, raw, expected) {
  if (!raw) return;
  for (const side of ['current', 'previous']) {
    const actual = raw.period?.[side];
    const wanted = expected[side];
    if (actual?.start !== wanted.start || actual?.end !== wanted.end) {
      throw new Error(`${name} period.${side} does not match requested week`);
    }
  }
}

export function selectBing(raw, mode) {
  if (mode === 'exclude') return null;
  if (mode === 'include' && !raw) {
    throw new Error('Bing fetch reported success but its input file is missing');
  }
  if (mode && !['include', 'exclude'].includes(mode)) {
    throw new Error(`Invalid OPEN_ANALYTICS_BING_INPUT: ${mode}`);
  }
  return raw;
}
