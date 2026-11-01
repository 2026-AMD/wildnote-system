// Chatbot
import { Feather, MaterialCommunityIcons } from '@expo/vector-icons';
import { useEffect, useMemo, useRef, useState } from 'react';
import {
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  ScrollViewInstance,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';

import { sendChatMessage } from '../../api/chat';
import { AppScreen } from '../../components/app/AppScreen';
import { useTheme } from '../../theme/useTheme';
import { radius, shadows, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import { useCitizenStore } from '../../store/citizenStore';

export default function Chatbot() {
  const chat = useCitizenStore((s) => s.chat);
  const pushChat = useCitizenStore((s) => s.pushChat);
  const chatConversationId = useCitizenStore((s) => s.chatConversationId);
  const setChatConversationId = useCitizenStore((s) => s.setChatConversationId);
  const [draft, setDraft] = useState('');
  const [typing, setTyping] = useState(false);
  const scrollRef = useRef<ScrollViewInstance>(null);

  useEffect(() => {
    scrollRef.current?.scrollToEnd({ animated: true });
  }, [chat.length, typing]);

  const colors = useTheme().colors;
  const styles = useMemo(() => StyleSheet.create({
  kav: {
    flex: 1,
  },
  messages: {
    flex: 1,
  },
  messagesContent: {
    paddingTop: spacing.sm,
    gap: spacing.md,
    paddingBottom: spacing.lg,
  },
  introCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    backgroundColor: colors.primary,
    borderRadius: radius.xl,
    padding: spacing.md,
    ...shadows.card,
  },
  introIcon: {
    width: 42,
    height: 42,
    borderRadius: 21,
    backgroundColor: 'rgba(255,255,255,0.18)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  introTexts: {
    gap: 2,
  },
  introTitle: {
    fontFamily: fontFamilies.headingSemi,
    fontSize: 16,
    color: colors.onPrimary,
  },
  introSub: {
    fontFamily: fontFamilies.body,
    fontSize: 12,
    color: colors.primaryLight,
  },
  botRow: {
    flexDirection: 'row',
    alignItems: 'flex-end',
    gap: spacing.sm,
    paddingRight: spacing.xl,
  },
  botAvatar: {
    width: 28,
    height: 28,
    borderRadius: 14,
    backgroundColor: colors.primaryLight,
    alignItems: 'center',
    justifyContent: 'center',
  },
  botBubble: {
    flexShrink: 1,
    backgroundColor: colors.surface,
    borderRadius: radius.lg,
    borderWidth: 1,
    borderColor: colors.border,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm,
    ...shadows.card,
  },
  botText: {
    fontFamily: fontFamilies.body,
    fontSize: 14,
    lineHeight: 21,
    color: colors.textPrimary,
  },
  typingText: {
    fontFamily: fontFamilies.body,
    fontSize: 13,
    color: colors.textMuted,
    fontStyle: 'italic',
  },
  userRow: {
    alignItems: 'flex-end',
    paddingLeft: spacing.xl,
  },
  userBubble: {
    maxWidth: '85%',
    backgroundColor: colors.primary,
    borderRadius: radius.lg,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.sm,
  },
  userText: {
    fontFamily: fontFamilies.body,
    fontSize: 14,
    lineHeight: 21,
    color: colors.onPrimary,
  },
  inputBar: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    paddingTop: spacing.sm,
  },
  input: {
    flex: 1,
    height: 46,
    borderRadius: radius.pill,
    borderWidth: 1,
    borderColor: colors.border,
    backgroundColor: colors.surface,
    paddingHorizontal: spacing.lg,
    fontFamily: fontFamilies.body,
    fontSize: 14,
    color: colors.textPrimary,
  },
  sendBtn: {
    width: 46,
    height: 46,
    borderRadius: 23,
    backgroundColor: colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
  },
  sendPressed: {
    opacity: 0.75,
  },
}), [colors]);

  const send = () => {
    const text = draft.trim();
    if (!text || typing) return;
    setDraft('');
    pushChat({
      id: `user-${Date.now()}`,
      role: 'user',
      text,
      time: 'Now',
    });
    setTyping(true);
    sendChatMessage(text, chat, chatConversationId)
      .then(({ conversationId, message }) => {
        if (conversationId) setChatConversationId(conversationId);
        pushChat(message);
      })
      .catch((error: unknown) => {
        const detail = error instanceof Error ? error.message : 'Please try again.';
        pushChat({
          id: `bot-error-${Date.now()}`,
          role: 'bot',
          text: `Sorry, I could not answer: ${detail}`,
          time: 'Now',
        });
      })
      .finally(() => {
        setTyping(false);
      });
  };

  return (
    <AppScreen title="Chatbot" showBell={false} fab={false} scroll={false}>
      <KeyboardAvoidingView
        style={styles.kav}
        behavior={Platform.OS === 'ios' ? 'padding' : undefined}
        keyboardVerticalOffset={90}
      >
        <ScrollView
          ref={scrollRef}
          style={styles.messages}
          contentContainerStyle={styles.messagesContent}
          showsVerticalScrollIndicator={false}
          keyboardShouldPersistTaps="handled"
        >
          <View style={styles.introCard}>
            <View style={styles.introIcon}>
              <MaterialCommunityIcons name="robot" size={24} color={colors.onPrimary} />
            </View>
            <View style={styles.introTexts}>
              <Text style={styles.introTitle}>Your nature companion</Text>
              <Text style={styles.introSub}>Explore with a little help</Text>
            </View>
          </View>

          {chat.map((msg) =>
            msg.role === 'bot' ? (
              <View key={msg.id} style={styles.botRow}>
                <View style={styles.botAvatar}>
                  <MaterialCommunityIcons
                    name="robot-outline"
                    size={15}
                    color={colors.primary}
                  />
                </View>
                <View style={styles.botBubble}>
                  <Text style={styles.botText}>{msg.text}</Text>
                </View>
              </View>
            ) : (
              <View key={msg.id} style={styles.userRow}>
                <View style={styles.userBubble}>
                  <Text style={styles.userText}>{msg.text}</Text>
                </View>
              </View>
            ),
          )}

          {typing ? (
            <View style={styles.botRow}>
              <View style={styles.botAvatar}>
                <MaterialCommunityIcons
                  name="robot-outline"
                  size={15}
                  color={colors.primary}
                />
              </View>
              <View style={styles.botBubble}>
                <Text style={styles.typingText}>Typing…</Text>
              </View>
            </View>
          ) : null}
        </ScrollView>

        <View style={styles.inputBar}>
          <TextInput
            style={styles.input}
            value={draft}
            onChangeText={setDraft}
            placeholder="Type a message..."
            placeholderTextColor={colors.textMuted}
            returnKeyType="send"
            onSubmitEditing={send}
          />
          <Pressable
            onPress={send}
            style={({ pressed }) => [styles.sendBtn, pressed && styles.sendPressed]}
            hitSlop={6}
          >
            <Feather name="arrow-up" size={18} color={colors.onPrimary} />
          </Pressable>
        </View>
      </KeyboardAvoidingView>
    </AppScreen>
  );
}
