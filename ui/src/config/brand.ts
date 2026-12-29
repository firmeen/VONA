/** Product identity. Provider IDs, credentials and protocol names are independent. */
export const brand = {
  name: "VONA", product: "VONA AI", shortName: "VONA",
  tagline: "Naturally Intelligent.",
  description: "VONA is an AI voice agent platform for businesses and individuals. Design conversations, configure phone connections and review agent runs.",
  assets: {
    logo: "/brand/vona-light.svg", dark: "/brand/vona-dark.svg",
    compact: "/brand/mark.svg", favicon: "/brand/mark.svg",
    icon: "/brand/icon.png", preview: "/brand/social.png", artwork: "/brand/voice.svg",
  },
  links: {
    repository: "https://github.com/firmeen/VONA" as string | null,
    docs: null, support: null, contact: null, website: null, social: [],
  },
  integrations: { repositoryLink: true, assistant: false, promotions: false },
  defaults: {
    uiLanguage: "en", locale: "th-TH", timeZone: "Asia/Bangkok",
    currency: "THB", country: "TH", callingCode: "+66",
    conversation: "th", fallback: "en",
    llm: { provider: "google", model: "gemini-3.5-flash-lite" },
    realtime: { provider: "google", language: "th" },
  },
} as const;
