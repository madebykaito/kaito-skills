/**
 * Bundle health checks D0–D5
 */

import { getReportPeriods, parseDateOnly } from './ga4-client.mjs';

function isMondayToSunday(startStr, endStr) {
  const start = parseDateOnly(startStr);
  const end = parseDateOnly(endStr);
  if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime())) return false;
  const diffDays = Math.round((end - start) / 86400000);
  return start.getDay() === 1 && end.getDay() === 0 && diffDays === 6;
}

export function buildHealthCheck({
  gsc,
  ga4,
  bing,
  overlapRate,
  healthConfig = {},
  period,
}) {
  const periods = period || getReportPeriods(process.env.REPORT_WEEK_END);
  const gscClicks = gsc?.overall?.clicks ?? 0;
  const minClicks = healthConfig.gscWeeklyClicksMin;
  const maxClicks = healthConfig.gscWeeklyClicksMax;

  const hasGsc = Boolean(gsc);
  const hasGa4 = Boolean(ga4);
  const hasBing = Boolean(bing);

  let d0 = 'manual';
  if (hasGsc || hasGa4 || hasBing) {
    d0 = hasGsc && hasGa4 ? 'api-auto' : 'partial';
  }

  const d2 = {
    pages: Boolean(gsc?.pages?.length || gsc?.dimensions?.pages?.length),
    queries: Boolean(gsc?.queries?.length || gsc?.dimensions?.queries?.length),
    countries: Boolean(gsc?.countries?.length || gsc?.dimensions?.countries?.length),
    devices: Boolean(gsc?.devices?.length || gsc?.dimensions?.devices?.length),
  };

  const magnitudeOk = !hasGsc || (minClicks === undefined && maxClicks === undefined)
    ? null
    : (minClicks === undefined || gscClicks >= minClicks) && (maxClicks === undefined || gscClicks <= maxClicks);

  return {
    d0_dataSource: d0,
    d1_periodAligned: isMondayToSunday(periods.current.start, periods.current.end),
    d1_note: `current ${periods.current.start}~${periods.current.end}`,
    d2_gscDimensionsComplete: d2,
    d3_ga4Present: hasGa4,
    d3_bingPresent: hasBing,
    d4_pageOverlapRate: hasGsc && hasGa4 ? overlapRate : null,
    d5_magnitudeReasonable: magnitudeOk,
    d5_note:
      !hasGsc
        ? 'GSC 缺失，未进行量级检查'
        : magnitudeOk === null
          ? '未配置项目量级区间，未进行量级检查'
          : !magnitudeOk
          ? `GSC 周点击 ${gscClicks} 超出 health 区间 [${minClicks}, ${maxClicks}]`
          : '',
  };
}
