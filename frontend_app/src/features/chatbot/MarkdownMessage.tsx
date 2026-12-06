import { useMemo } from 'react';
import {
  Linking,
  Platform,
  ScrollView,
  StyleSheet,
  Text,
  TextStyle,
  View,
} from 'react-native';

import { radius, spacing } from '../../theme/layout';
import { fontFamilies } from '../../theme/typography';
import { useTheme } from '../../theme/useTheme';

export type InlineToken =
  | { type: 'text'; text: string }
  | { type: 'bold_italic'; text: string }
  | { type: 'bold'; text: string }
  | { type: 'italic'; text: string }
  | { type: 'code'; text: string }
  | { type: 'link'; label: string; url: string };

export type MarkdownBlock =
  | { type: 'heading'; level: 1 | 2 | 3 | 4; text: string }
  | { type: 'paragraph'; text: string }
  | { type: 'list_item'; ordered: boolean; marker: string; text: string }
  | { type: 'table'; headers: string[]; rows: string[][] }
  | { type: 'blockquote'; text: string }
  | { type: 'code_block'; language: string; code: string }
  | { type: 'hr' };

const MONOSPACE_FONT = Platform.select({
  ios: 'Menlo',
  android: 'monospace',
  default: 'monospace',
});

const TABLE_SEPARATOR_RE = /^\s*\|?(?:\s*:?-{3,}:?\s*\|)+\s*:?-{3,}:?\s*\|?\s*$|^\s*\|?\s*:?-{3,}:?\s*\|?\s*$/;
const HEADING_RE = /^(#{1,4})\s+(.+)$/;
const BULLET_RE = /^\s*[-*•]\s+(.+)$/;
const ORDERED_RE = /^\s*(\d+\.)\s+(.+)$/;
const BLOCKQUOTE_RE = /^\s*>\s?(.*)$/;
const HR_RE = /^\s*(?:-{3,}|\*{3,}|_{3,})\s*$/;
const FENCE_OPEN_RE = /^```([A-Za-z0-9_+-]*)\s*$/;

function isTableRow(line: string): boolean {
  const trimmed = line.trim();
  return trimmed.includes('|') && trimmed.length >= 3;
}

function splitTableRow(line: string): string[] {
  let trimmed = line.trim();
  if (trimmed.startsWith('|')) trimmed = trimmed.slice(1);
  if (trimmed.endsWith('|')) trimmed = trimmed.slice(0, -1);
  return trimmed.split('|').map((cell) => cell.trim());
}

function normalizeRow(cells: string[], columnCount: number): string[] {
  if (cells.length === columnCount) return cells;
  if (cells.length > columnCount) return cells.slice(0, columnCount);
  return [...cells, ...Array<string>(columnCount - cells.length).fill('')];
}

/**
 * Parse inline markdown emphasis, inline code, and links into flat tokens.
 */
export function parseInlineTokens(text: string): InlineToken[] {
  const tokens: InlineToken[] = [];
  const pattern =
    /(\*\*\*(.+?)\*\*\*|\*\*(.+?)\*\*|__(.+?)__|(?<!\*)\*([^*]+?)\*(?!\*)|(?<!\w)_([^_]+?)_(?!\w)|`([^`]+?)`|\[([^\]]+)\]\((https?:\/\/[^\s)]+)\))/g;

  let lastIndex = 0;
  let match: RegExpExecArray | null;

  while ((match = pattern.exec(text)) !== null) {
    if (match.index > lastIndex) {
      tokens.push({ type: 'text', text: text.slice(lastIndex, match.index) });
    }
    if (match[2] !== undefined) {
      tokens.push({ type: 'bold_italic', text: match[2] });
    } else if (match[3] !== undefined) {
      tokens.push({ type: 'bold', text: match[3] });
    } else if (match[4] !== undefined) {
      tokens.push({ type: 'bold', text: match[4] });
    } else if (match[5] !== undefined) {
      tokens.push({ type: 'italic', text: match[5] });
    } else if (match[6] !== undefined) {
      tokens.push({ type: 'italic', text: match[6] });
    } else if (match[7] !== undefined) {
      tokens.push({ type: 'code', text: match[7] });
    } else if (match[8] !== undefined && match[9] !== undefined) {
      tokens.push({ type: 'link', label: match[8], url: match[9] });
    }
    lastIndex = pattern.lastIndex;
  }

  if (lastIndex < text.length) {
    tokens.push({ type: 'text', text: text.slice(lastIndex) });
  }
  return tokens.length > 0 ? tokens : [{ type: 'text', text }];
}

/**
 * Parse markdown text into structural blocks for native React Native rendering.
 */
export function parseMarkdownBlocks(content: string): MarkdownBlock[] {
  const lines = content.replace(/\r\n?/g, '\n').split('\n');
  const blocks: MarkdownBlock[] = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.trim();

    if (!trimmed) {
      i += 1;
      continue;
    }

    // Fenced code block
    const fenceMatch = FENCE_OPEN_RE.exec(trimmed);
    if (fenceMatch) {
      const language = fenceMatch[1] ?? '';
      const codeLines: string[] = [];
      i += 1;
      while (i < lines.length && !lines[i].trim().startsWith('```')) {
        codeLines.push(lines[i]);
        i += 1;
      }
      if (i < lines.length) i += 1;
      blocks.push({ type: 'code_block', language, code: codeLines.join('\n') });
      continue;
    }

    // Markdown table: header row + separator row
    if (
      i + 1 < lines.length &&
      isTableRow(line) &&
      TABLE_SEPARATOR_RE.test(lines[i + 1])
    ) {
      const headers = splitTableRow(line);
      const colCount = Math.max(headers.length, 1);
      const rows: string[][] = [];
      i += 2;
      while (i < lines.length && isTableRow(lines[i]) && !TABLE_SEPARATOR_RE.test(lines[i])) {
        rows.push(normalizeRow(splitTableRow(lines[i]), colCount));
        i += 1;
      }
      blocks.push({ type: 'table', headers: normalizeRow(headers, colCount), rows });
      continue;
    }

    // Heading
    const headingMatch = HEADING_RE.exec(trimmed);
    if (headingMatch) {
      const level = Math.min(headingMatch[1].length, 4) as 1 | 2 | 3 | 4;
      blocks.push({ type: 'heading', level, text: headingMatch[2].trim() });
      i += 1;
      continue;
    }

    // Horizontal rule
    if (HR_RE.test(trimmed)) {
      blocks.push({ type: 'hr' });
      i += 1;
      continue;
    }

    // Blockquote (group consecutive > lines)
    if (BLOCKQUOTE_RE.test(line)) {
      const quoteLines: string[] = [];
      while (i < lines.length) {
        const qm = BLOCKQUOTE_RE.exec(lines[i]);
        if (!qm) break;
        quoteLines.push(qm[1]);
        i += 1;
      }
      blocks.push({ type: 'blockquote', text: quoteLines.join('\n').trim() });
      continue;
    }

    // Bullet list item
    const bulletMatch = BULLET_RE.exec(line);
    if (bulletMatch) {
      blocks.push({
        type: 'list_item',
        ordered: false,
        marker: '•',
        text: bulletMatch[1].trim(),
      });
      i += 1;
      continue;
    }

    // Numbered list item
    const orderedMatch = ORDERED_RE.exec(line);
    if (orderedMatch) {
      blocks.push({
        type: 'list_item',
        ordered: true,
        marker: orderedMatch[1],
        text: orderedMatch[2].trim(),
      });
      i += 1;
      continue;
    }

    // Paragraph (join consecutive plain lines until blank/block boundary)
    const paraLines: string[] = [];
    while (i < lines.length) {
      const cur = lines[i];
      const curTrimmed = cur.trim();
      if (
        !curTrimmed ||
        FENCE_OPEN_RE.test(curTrimmed) ||
        HEADING_RE.test(curTrimmed) ||
        HR_RE.test(curTrimmed) ||
        BLOCKQUOTE_RE.test(cur) ||
        BULLET_RE.test(cur) ||
        ORDERED_RE.test(cur) ||
        (i + 1 < lines.length && isTableRow(cur) && TABLE_SEPARATOR_RE.test(lines[i + 1]))
      ) {
        break;
      }
      paraLines.push(curTrimmed);
      i += 1;
    }
    if (paraLines.length > 0) {
      blocks.push({ type: 'paragraph', text: paraLines.join(' ') });
    }
  }

  return blocks;
}

function InlineText({
  text,
  baseStyle,
  boldStyle,
  italicStyle,
  codeStyle,
  linkStyle,
}: {
  text: string;
  baseStyle: TextStyle;
  boldStyle: TextStyle;
  italicStyle: TextStyle;
  codeStyle: TextStyle;
  linkStyle: TextStyle;
}) {
  const tokens = useMemo(() => parseInlineTokens(text), [text]);
  return (
    <Text style={baseStyle}>
      {tokens.map((token, idx) => {
        if (token.type === 'bold_italic') {
          return (
            <Text key={idx} style={[boldStyle, italicStyle]}>
              {token.text}
            </Text>
          );
        }
        if (token.type === 'bold') {
          return (
            <Text key={idx} style={boldStyle}>
              {token.text}
            </Text>
          );
        }
        if (token.type === 'italic') {
          return (
            <Text key={idx} style={italicStyle}>
              {token.text}
            </Text>
          );
        }
        if (token.type === 'code') {
          return (
            <Text key={idx} style={codeStyle}>
              {` ${token.text} `}
            </Text>
          );
        }
        if (token.type === 'link') {
          return (
            <Text
              key={idx}
              style={linkStyle}
              onPress={() => {
                if (/^https?:\/\//i.test(token.url)) {
                  void Linking.openURL(token.url);
                }
              }}
            >
              {token.label}
            </Text>
          );
        }
        return <Text key={idx}>{token.text}</Text>;
      })}
    </Text>
  );
}

export function MarkdownMessage({ content }: { content: string }) {
  const colors = useTheme().colors;
  const blocks = useMemo(() => parseMarkdownBlocks(content), [content]);

  const styles = useMemo(
    () =>
      StyleSheet.create({
        container: {
          gap: spacing.xs + 2,
        },
        bodyText: {
          fontFamily: fontFamilies.body,
          fontSize: 14,
          lineHeight: 21,
          color: colors.textPrimary,
        },
        bold: {
          fontFamily: fontFamilies.bodyBold,
        },
        italic: {
          fontStyle: 'italic',
        },
        inlineCode: {
          fontFamily: MONOSPACE_FONT,
          fontSize: 13,
          backgroundColor: colors.bg,
          color: colors.textPrimary,
        },
        link: {
          color: colors.primary,
          textDecorationLine: 'underline',
          fontFamily: fontFamilies.bodyMedium,
        },
        h1: {
          fontFamily: fontFamilies.bodyBold,
          fontSize: 16,
          lineHeight: 23,
          color: colors.textPrimary,
          marginTop: 2,
        },
        h2: {
          fontFamily: fontFamilies.bodyBold,
          fontSize: 15,
          lineHeight: 21,
          color: colors.textPrimary,
          marginTop: spacing.xs,
        },
        h3: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 14,
          lineHeight: 20,
          color: colors.textPrimary,
          marginTop: 2,
        },
        listRow: {
          flexDirection: 'row',
          alignItems: 'flex-start',
          gap: 6,
          paddingLeft: 2,
        },
        listMarker: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 14,
          lineHeight: 21,
          color: colors.primary,
          minWidth: 14,
        },
        listBody: {
          flex: 1,
        },
        tableWrap: {
          borderWidth: 1,
          borderColor: colors.border,
          borderRadius: radius.md,
          overflow: 'hidden',
          marginVertical: 2,
        },
        tableHeaderRow: {
          flexDirection: 'row',
          backgroundColor: colors.accentSoft,
          borderBottomWidth: 1,
          borderBottomColor: colors.border,
        },
        tableRow: {
          flexDirection: 'row',
          backgroundColor: colors.surface,
        },
        tableRowAlt: {
          backgroundColor: colors.bg,
        },
        tableRowBorder: {
          borderBottomWidth: StyleSheet.hairlineWidth,
          borderBottomColor: colors.border,
        },
        tableCell: {
          paddingHorizontal: spacing.sm,
          paddingVertical: 6,
        },
        tableCellDivider: {
          borderRightWidth: StyleSheet.hairlineWidth,
          borderRightColor: colors.border,
        },
        tableHeaderText: {
          fontFamily: fontFamilies.bodySemi,
          fontSize: 12.5,
          lineHeight: 18,
          color: colors.textPrimary,
        },
        tableCellText: {
          fontFamily: fontFamilies.body,
          fontSize: 12.5,
          lineHeight: 18,
          color: colors.textPrimary,
        },
        blockquote: {
          borderLeftWidth: 3,
          borderLeftColor: colors.primary,
          backgroundColor: colors.bg,
          borderRadius: radius.sm,
          paddingHorizontal: spacing.sm,
          paddingVertical: 6,
        },
        codeBlock: {
          backgroundColor: colors.bg,
          borderWidth: 1,
          borderColor: colors.border,
          borderRadius: radius.md,
          padding: spacing.sm,
        },
        codeBlockText: {
          fontFamily: MONOSPACE_FONT,
          fontSize: 12.5,
          lineHeight: 18,
          color: colors.textPrimary,
        },
        hr: {
          height: 1,
          backgroundColor: colors.border,
          marginVertical: 2,
        },
      }),
    [colors],
  );

  return (
    <View style={styles.container}>
      {blocks.map((block, index) => {
        if (block.type === 'heading') {
          const hStyle =
            block.level === 1 ? styles.h1 : block.level === 2 ? styles.h2 : styles.h3;
          return (
            <InlineText
              key={index}
              text={block.text}
              baseStyle={hStyle}
              boldStyle={styles.bold}
              italicStyle={styles.italic}
              codeStyle={styles.inlineCode}
              linkStyle={styles.link}
            />
          );
        }

        if (block.type === 'list_item') {
          return (
            <View key={index} style={styles.listRow}>
              <Text style={styles.listMarker}>{block.marker}</Text>
              <View style={styles.listBody}>
                <InlineText
                  text={block.text}
                  baseStyle={styles.bodyText}
                  boldStyle={styles.bold}
                  italicStyle={styles.italic}
                  codeStyle={styles.inlineCode}
                  linkStyle={styles.link}
                />
              </View>
            </View>
          );
        }

        if (block.type === 'table') {
          const isTwoCol = block.headers.length === 2;
          const colStyle = (colIdx: number) =>
            isTwoCol
              ? { flex: colIdx === 0 ? 0.9 : 1.4, minWidth: 0 }
              : { width: 120 };

          const tableContent = (
            <View style={isTwoCol ? undefined : { minWidth: block.headers.length * 120 }}>
              <View style={styles.tableHeaderRow}>
                {block.headers.map((header, colIdx) => (
                  <View
                    key={colIdx}
                    style={[
                      styles.tableCell,
                      colStyle(colIdx),
                      colIdx < block.headers.length - 1 && styles.tableCellDivider,
                    ]}
                  >
                    <InlineText
                      text={header}
                      baseStyle={styles.tableHeaderText}
                      boldStyle={styles.bold}
                      italicStyle={styles.italic}
                      codeStyle={styles.inlineCode}
                      linkStyle={styles.link}
                    />
                  </View>
                ))}
              </View>
              {block.rows.map((row, rowIdx) => (
                <View
                  key={rowIdx}
                  style={[
                    styles.tableRow,
                    rowIdx % 2 === 1 && styles.tableRowAlt,
                    rowIdx < block.rows.length - 1 && styles.tableRowBorder,
                  ]}
                >
                  {row.map((cell, colIdx) => (
                    <View
                      key={colIdx}
                      style={[
                        styles.tableCell,
                        colStyle(colIdx),
                        colIdx < row.length - 1 && styles.tableCellDivider,
                      ]}
                    >
                      <InlineText
                        text={cell}
                        baseStyle={styles.tableCellText}
                        boldStyle={styles.bold}
                        italicStyle={styles.italic}
                        codeStyle={styles.inlineCode}
                        linkStyle={styles.link}
                      />
                    </View>
                  ))}
                </View>
              ))}
            </View>
          );

          return (
            <View key={index} style={styles.tableWrap}>
              {isTwoCol ? (
                tableContent
              ) : (
                <ScrollView horizontal showsHorizontalScrollIndicator={false}>
                  {tableContent}
                </ScrollView>
              )}
            </View>
          );
        }

        if (block.type === 'blockquote') {
          return (
            <View key={index} style={styles.blockquote}>
              <InlineText
                text={block.text}
                baseStyle={styles.bodyText}
                boldStyle={styles.bold}
                italicStyle={styles.italic}
                codeStyle={styles.inlineCode}
                linkStyle={styles.link}
              />
            </View>
          );
        }

        if (block.type === 'code_block') {
          return (
            <View key={index} style={styles.codeBlock}>
              <Text style={styles.codeBlockText}>{block.code}</Text>
            </View>
          );
        }

        if (block.type === 'hr') {
          return <View key={index} style={styles.hr} />;
        }

        return (
          <InlineText
            key={index}
            text={block.text}
            baseStyle={styles.bodyText}
            boldStyle={styles.bold}
            italicStyle={styles.italic}
            codeStyle={styles.inlineCode}
            linkStyle={styles.link}
          />
        );
      })}
    </View>
  );
}

export default MarkdownMessage;
