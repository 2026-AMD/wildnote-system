// persist
import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';

const PREFIX = 'wildnote.';

function webKey(key: string): string {
  return key.startsWith(PREFIX) ? key : `${PREFIX}${key}`;
}

async function webGet(key: string): Promise<string | null> {
  try {
    return globalThis.localStorage?.getItem(webKey(key)) ?? null;
  } catch {
    return null;
  }
}

async function webSet(key: string, value: string): Promise<void> {
  try {
    globalThis.localStorage?.setItem(webKey(key), value);
  } catch {
  }
}

async function webRemove(key: string): Promise<void> {
  try {
    globalThis.localStorage?.removeItem(webKey(key));
  } catch {
  }
}

export async function getItem(key: string): Promise<string | null> {
  if (Platform.OS === 'web') return webGet(key);
  return SecureStore.getItemAsync(key);
}

export async function setItem(key: string, value: string): Promise<void> {
  if (Platform.OS === 'web') return webSet(key, value);
  return SecureStore.setItemAsync(key, value);
}

export async function removeItem(key: string): Promise<void> {
  if (Platform.OS === 'web') return webRemove(key);
  return SecureStore.deleteItemAsync(key);
}
