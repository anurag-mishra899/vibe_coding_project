const RTF_HEADER = /^\{\s*\\rtf/i;

function decodeRtfToMarkdown(rtf: string): string {
  const stripped = rtf
    .replace(/\\par[d]?/g, "\n\n")
    .replace(/\\'([0-9a-fA-F]{2})/g, (_, hex) =>
      String.fromCharCode(parseInt(hex, 16)),
    )
    .replace(/\\tab/g, "\t")
    .replace(/\\([A-Za-z]+)\d*/g, (match, control) => {
      switch (control) {
        case "b":
          return "**";
        case "b0":
          return "**";
        case "i":
          return "_";
        case "i0":
          return "_";
        case "ul":
          return "<u>";
        case "ulnone":
          return "</u>";
        default:
          return "";
      }
    })
    .replace(/[{}]/g, "")
    .replace(/\\[A-Za-z]+\s?/g, "")
    .replace(/\s+\n/g, "\n")
    .trim();

  return stripped;
}

export function normalizeContent(raw: string): { markdown: string; isRtf: boolean } {
  if (RTF_HEADER.test(raw)) {
    return {
      markdown: decodeRtfToMarkdown(raw),
      isRtf: true,
    };
  }

  return {
    markdown: raw,
    isRtf: false,
  };
}
