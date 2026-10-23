import { TextStyle } from 'react-native';

export const fontFamilies = {
  heading: 'PlayfairDisplay_700Bold',
  headingSemi: 'PlayfairDisplay_600SemiBold',
  body: 'Inter_400Regular',
  bodyMedium: 'Inter_500Medium',
  bodySemi: 'Inter_600SemiBold',
  bodyBold: 'Inter_700Bold',
} as const;

export const typography = {
  h1: {
    fontFamily: fontFamilies.heading,
    fontSize: 30,
    lineHeight: 38,
    color: '#ffffffff',
  },
  h2: {
    fontFamily: fontFamilies.heading,
    fontSize: 24,
    lineHeight: 32,
    color: '#16361E',
  },
  h3: {
    fontFamily: fontFamilies.headingSemi,
    fontSize: 20,
    lineHeight: 28,
    color: '#16361E',
  },
  subtitle: {
    fontFamily: fontFamilies.body,
    fontSize: 15,
    lineHeight: 22,
    color: '#667062',
  },
  label: {
    fontFamily: fontFamilies.bodyMedium,
    fontSize: 13,
    lineHeight: 18,
    color: '#16361E',
  },
  input: {
    fontFamily: fontFamilies.body,
    fontSize: 15,
    lineHeight: 20,
    color: '#16361E',
  },
  button: {
    fontFamily: fontFamilies.bodySemi,
    fontSize: 16,
    lineHeight: 20,
  },
  caption: {
    fontFamily: fontFamilies.body,
    fontSize: 12,
    lineHeight: 16,
    color: '#667062',
  },
  link: {
    fontFamily: fontFamilies.bodyMedium,
    fontSize: 14,
    lineHeight: 20,
    color: '#034001',
  },
} satisfies Record<string, TextStyle>;
