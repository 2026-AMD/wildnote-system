// mapTheme
import type { ThemeFamily } from '../../theme/useTheme';

export interface MapThemeColors {
  pinFill: string;
  pinStroke: string;
  heatLowRgb: string;
  heatHighRgb: string;
  mapBg: string;
}

export function getMapTheme(family: ThemeFamily, dark: boolean): MapThemeColors {
  if (family === 'animal') {
    return dark
      ? {
          pinFill: '#8B5E3C',
          pinStroke: '#A67052',
          heatLowRgb: '107,80,58',
          heatHighRgb: '139,94,60',
          mapBg: '#2A231D',
        }
      : {
          pinFill: '#8B5E3C',
          pinStroke: '#E07A5F',
          heatLowRgb: '201,165,126',
          heatHighRgb: '139,94,60',
          mapBg: '#F2E8DC',
        };
  }
  return {
    pinFill: '#97BF04',
    pinStroke: '#034001',
    heatLowRgb: '151,191,4',
    heatHighRgb: '3,64,1',
    mapBg: dark ? '#0f1a10' : '#e8eee3',
  };
}
