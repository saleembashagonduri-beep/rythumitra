export type AppLanguage = "English" | "తెలుగు" | "हिन्दी" | "தமிழ்" | "ಕನ್ನಡ" | "मराठी" | "Kiswahili";

export const LANGUAGE_OPTIONS: {
  value: AppLanguage;
  short: string;
  label: string;
  locale: string;
}[] = [
  { value: "English", short: "EN", label: "English", locale: "en-IN" },
  { value: "తెలుగు", short: "TE", label: "తెలుగు (Telugu)", locale: "te-IN" },
  { value: "हिन्दी", short: "HI", label: "हिन्दी (Hindi)", locale: "hi-IN" },
  { value: "தமிழ்", short: "TA", label: "தமிழ் (Tamil)", locale: "ta-IN" },
  { value: "ಕನ್ನಡ", short: "KN", label: "ಕನ್ನಡ (Kannada)", locale: "kn-IN" },
  { value: "मराठी", short: "MR", label: "मराठी (Marathi)", locale: "mr-IN" },
  { value: "Kiswahili", short: "SW", label: "Kiswahili", locale: "sw-KE" },
];

export const LANG_STORAGE_KEY = "rythu_mitra_lang";

export function normalizeLanguage(raw?: string | null): AppLanguage {
  const val = (raw || "").trim();
  const found = LANGUAGE_OPTIONS.find(
    (o) =>
      o.value === val ||
      o.short.toLowerCase() === val.toLowerCase() ||
      o.label.toLowerCase().includes(val.toLowerCase()),
  );
  return found ? found.value : "English";
}

type LangDict = Record<string, string>;

// Exact UI phrase dictionary: English -> translated string
const DICTS: Record<Exclude<AppLanguage, "English">, LangDict> = {
  తెలుగు: {
    // Nav & Shell
    "FARM INTELLIGENCE": "వ్యవసాయ మేధస్సు",
    ADMINISTRATION: "పరిపాలన",
    Overview: "సమీక్ష",
    "My Farm": "నా పొలం",
    "Crop Management": "పంట నిర్వహణ",
    "Disease Detection": "వ్యాధి నిర్ధారణ",
    "Smart Weather": "స్మార్ట్ వాతావరణం",
    "Market Prices": "మార్కెట్ ధరలు",
    "Global Market Prices": "ప్రపంచ & భారత మార్కెట్ ధరలు",
    "Soil Health": "నేల ఆరోగ్యం",
    "AI Assistant": "AI సహాయకుడు",
    "Farming Calendar": "వ్యవసాయ క్యాలెండర్",
    Community: "సమాజం",
    "Knowledge Center": "జ్ఞాన కేంద్రం",
    "Government Schemes": "ప్రభుత్వ పథకాలు",
    "Mitra Pro": "మిత్ర ప్రో",
    "Unlock deeper farm insights": "లోతైన వ్యవసాయ సమాచారాన్ని పొందండి",
    "Admin portal": "అడ్మిన్ పోర్టల్",
    "Farmer view": "రైతు వీక్షణ",
    "System healthy": "సిస్టమ్ బాగుంది",
    "All services operational": "అన్ని సేవలు పనిచేస్తున్నాయి",
    Home: "హోమ్",
    // Public
    About: "గురించి",
    Features: "ఫీచర్లు",
    Contact: "సంప్రదించండి",
    Login: "లాగిన్",
    "Get Started": "ప్రారంభించండి",
    "Search farms, crops, or ask Mitra...": "పొలాలు, పంటలు వెతకండి లేదా మిత్రను అడగండి...",
    // Headers & Common
    "AI Disease Detection": "AI వ్యాధి నిర్ధారణ",
    "Identify crop stress and disease in seconds.": "క్షణాలలో పంట ఒత్తిడి మరియు వ్యాధులను గుర్తించండి.",
    "View previous reports": "మునుపటి నివేదికలను చూడండి",
    "Total scans": "మొత్తం స్కాన్‌లు",
    Healthy: "ఆరోగ్యంగా ఉంది",
    "Needs attention": "శ్రద్ధ అవసరం",
    "Avg confidence": "సగటు ఖచ్చితత్వం",
    "Upload a crop photo": "పంట ఫోటోను అప్‌లోడ్ చేయండి",
    "Analyze crop": "పంటను విశ్లేషించండి",
    "Analyzing...": "విశ్లేషిస్తోంది...",
    "Recommended treatment": "సిఫార్సు చేసిన చికిత్స",
    Symptoms: "లక్షణాలు",
    Prevention: "నివారణ",
    "Schedule treatment": "చికిత్సను షెడ్యూల్ చేయండి",
    "Crop type": "పంట రకం",
    Language: "భాష",
    "Optional symptom notes": "అదనపు లక్షణాల గమనికలు",
    // Markets
    "Market index": "మార్కెట్ సూచీ",
    "Crops tracked": "ట్రాక్ చేసిన పంటలు",
    Markets: "మార్కెట్లు",
    "Price alerts": "ధర అలర్ట్‌లు",
    "Price movement": "ధర మార్పు",
    "Top movers": "అగ్ర మార్పులు",
    "Set price alert": "ధర అలర్ట్ పెట్టండి",
    "Set alert": "అలర్ట్ పెట్టండి",
    "Add alert": "అలర్ట్ జోడించండి",
    "All India": "అఖిల భారతదేశం",
    "All districts": "అన్ని జిల్లాలు",
    All: "అన్నీ",
    Cereals: "ధాన్యాలు",
    Pulses: "పప్పుధాన్యాలు",
    Oilseeds: "నూనె గింజలు",
    "Cash Crops": "వాణిజ్య పంటలు",
    Spices: "సుగంధ ద్రవ్యాలు",
    Vegetables: "కూరగాయలు",
    Fruits: "పండ్లు",
    "Crop & Variety": "పంట & రకం",
    Category: "వర్గం",
    "Market / Location": "మార్కెట్ / ప్రాంతం",
    "Min – Max": "కనిష్ట – గరిష్ట",
    "Modal Price": "మోడల్ ధర",
    MSP: "కనీస మద్దతు ధర",
    Change: "మార్పు",
    Trend: "ధోరణి",
    "Search crop, variety, district, mandi...": "పంట, రకం, జిల్లా, మండి వెతకండి...",
    // Actions & Misc
    Cancel: "రద్దు చేయండి",
    Save: "సేవ్ చేయండి",
    "Create alert": "అలర్ట్ సృష్టించండి",
    "Sign out": "సైన్ అవుట్",
    Profile: "ప్రొఫైల్",
    Settings: "సెట్టింగ్‌లు",
    Notifications: "నోటిఫికేషన్లు",
    "Mark all read": "అన్నీ చదివినట్లు గుర్తించండి",
    Today: "ఈరోజు",
    "This week": "ఈ వారం",
    "Add crop": "పంట జోడించండి",
    "Add farm": "పొలం జోడించండి",
    "Add activity": "పని జోడించండి",
    "Upload soil report": "నేల నివేదిక అప్‌లోడ్ చేయండి",
    "Ask Mitra": "మిత్రను అడగండి",
    Send: "పంపండి",
    Copy: "కాపీ చేయండి",
    Listen: "వినండి",
    Stop: "ఆపండి",
  },
  हिन्दी: {
    // Nav & Shell
    "FARM INTELLIGENCE": "कृषि बुद्धिमत्ता",
    ADMINISTRATION: "प्रशासन",
    Overview: "सारांश",
    "My Farm": "मेरा खेत",
    "Crop Management": "फसल प्रबंधन",
    "Disease Detection": "रोग पहचान",
    "Smart Weather": "स्मार्ट मौसम",
    "Market Prices": "मंडी भाव",
    "Global Market Prices": "भारत व वैश्विक मंडी भाव",
    "Soil Health": "मिट्टी स्वास्थ्य",
    "AI Assistant": "AI सहायक",
    "Farming Calendar": "कृषि कैलेंडर",
    Community: "समुदाय",
    "Knowledge Center": "ज्ञान केंद्र",
    "Government Schemes": "सरकारी योजनाएं",
    "Mitra Pro": "मित्र प्रो",
    "Unlock deeper farm insights": "गहरी कृषि जानकारी पाएं",
    "Admin portal": "एडमिन पोर्टल",
    "Farmer view": "किसान दृश्य",
    "System healthy": "सिस्टम स्वस्थ",
    "All services operational": "सभी सेवाएं चालू हैं",
    Home: "होम",
    // Public
    About: "हमारे बारे में",
    Features: "विशेषताएं",
    Contact: "संपर्क",
    Login: "लॉग इन",
    "Get Started": "शुरू करें",
    "Search farms, crops, or ask Mitra...": "खेत, फसल खोजें या मित्र से पूछें...",
    // Headers & Common
    "AI Disease Detection": "AI रोग पहचान",
    "Identify crop stress and disease in seconds.": "कुछ सेकंड में फसल के रोग और तनाव की पहचान करें।",
    "View previous reports": "पिछली रिपोर्ट देखें",
    "Total scans": "कुल स्कैन",
    Healthy: "स्वस्थ",
    "Needs attention": "ध्यान देने योग्य",
    "Avg confidence": "औसत सटीकता",
    "Upload a crop photo": "फसल की फोटो अपलोड करें",
    "Analyze crop": "फसल का विश्लेषण करें",
    "Analyzing...": "विश्लेषण हो रहा है...",
    "Recommended treatment": "अनुशंसित उपचार",
    Symptoms: "लक्षण",
    Prevention: "रोकथाम",
    "Schedule treatment": "उपचार शेड्यूल करें",
    "Crop type": "फसल का प्रकार",
    Language: "भाषा",
    "Optional symptom notes": "अतिरिक्त लक्षण नोट्स",
    // Markets
    "Market index": "बाज़ार सूचकांक",
    "Crops tracked": "ट्रैक की गई फसलें",
    Markets: "मंडियां",
    "Price alerts": "भाव अलर्ट",
    "Price movement": "भाव में उतार-चढ़ाव",
    "Top movers": "प्रमुख बदलाव",
    "Set price alert": "भाव अलर्ट सेट करें",
    "Set alert": "अलर्ट सेट करें",
    "Add alert": "अलर्ट जोड़ें",
    "All India": "संपूर्ण भारत",
    "All districts": "सभी जिले",
    All: "सभी",
    Cereals: "अनाज",
    Pulses: "दलहन",
    Oilseeds: "तिलहन",
    "Cash Crops": "नकदी फसलें",
    Spices: "मसाले",
    Vegetables: "सब्जियां",
    Fruits: "फल",
    "Crop & Variety": "फसल व किस्म",
    Category: "श्रेणी",
    "Market / Location": "मंडी / स्थान",
    "Min – Max": "न्यूनतम – अधिकतम",
    "Modal Price": "मॉडल भाव",
    MSP: "न्यूनतम समर्थन मूल्य",
    Change: "बदलाव",
    Trend: "रुझान",
    "Search crop, variety, district, mandi...": "फसल, किस्म, जिला, मंडी खोजें...",
    // Actions & Misc
    Cancel: "रद्द करें",
    Save: "सहेजें",
    "Create alert": "अलर्ट बनाएं",
    "Sign out": "साइन आउट",
    Profile: "प्रोफ़ाइल",
    Settings: "सेटिंग्स",
    Notifications: "सूचनाएं",
    "Mark all read": "सभी पढ़ा हुआ चिह्नित करें",
    Today: "आज",
    "This week": "इस सप्ताह",
    "Add crop": "फसल जोड़ें",
    "Add farm": "खेत जोड़ें",
    "Add activity": "कार्य जोड़ें",
    "Upload soil report": "मिट्टी रिपोर्ट अपलोड करें",
    "Ask Mitra": "मित्र से पूछें",
    Send: "भेजें",
    Copy: "कॉपी करें",
    Listen: "सुनें",
    Stop: "रोकें",
  },
  தமிழ்: {
    "FARM INTELLIGENCE": "வேளாண் அறிவு",
    Overview: "கண்ணோட்டம்",
    "My Farm": "என் பண்ணை",
    "Crop Management": "பயிர் மேலாண்மை",
    "Disease Detection": "நோய் கண்டறிதல்",
    "Smart Weather": "ஸ்மார்ட் வானிலை",
    "Market Prices": "சந்தை விலைகள்",
    "Global Market Prices": "சந்தை விலைகள்",
    "Soil Health": "மண் வளம்",
    "AI Assistant": "AI உதவியாளர்",
    "Farming Calendar": "வேளாண் நாட்காட்டி",
    Community: "சமூகம்",
    "Knowledge Center": "அறிவு மையம்",
    "Government Schemes": "அரசு திட்டங்கள்",
    Home: "முகப்பு",
    "Market index": "சந்தை குறியீடு",
    "Crops tracked": "கண்காணிக்கப்படும் பயிர்கள்",
    Markets: "சந்தைகள்",
    "Price alerts": "விலை எச்சரிக்கைகள்",
    "All India": "அனைத்து இந்தியா",
    "All districts": "அனைத்து மாவட்டங்கள்",
    All: "அனைத்தும்",
    Cereals: "தானியங்கள்",
    Pulses: "பருப்பு வகைகள்",
    Oilseeds: "எண்ணெய் வித்துக்கள்",
    "Cash Crops": "பணப் பயிர்கள்",
    Spices: "மசாலாப் பொருட்கள்",
    Vegetables: "காய்கறிகள்",
    Fruits: "பழங்கள்",
    "Modal Price": "மாதிரி விலை",
    Change: "மாற்றம்",
    Trend: "போக்கு",
    "Top movers": "முக்கிய மாற்றங்கள்",
    Cancel: "ரத்து செய்",
    Save: "சேமி",
    Language: "மொழி",
  },
  ಕನ್ನಡ: {
    "FARM INTELLIGENCE": "ಕೃಷಿ ಬುದ್ಧಿಮತ್ತೆ",
    Overview: "ಅವಲೋಕನ",
    "My Farm": "ನನ್ನ ಕೃಷಿಭೂಮಿ",
    "Crop Management": "ಬೆಳೆ ನಿರ್ವಹಣೆ",
    "Disease Detection": "ರೋಗ ಪತ್ತೆ",
    "Smart Weather": "ಸ್ಮಾರ್ಟ್ ಹವಾಮಾನ",
    "Market Prices": "ಮಾರುಕಟ್ಟೆ ಬೆಲೆಗಳು",
    "Global Market Prices": "ಮಾರುಕಟ್ಟೆ ಬೆಲೆಗಳು",
    "Soil Health": "ಮಣ್ಣಿನ ಆರೋಗ್ಯ",
    "AI Assistant": "AI ಸಹಾಯಕ",
    "Farming Calendar": "ಕೃಷಿ ಕ್ಯಾಲೆಂಡರ್",
    Community: "ಸಮುದಾಯ",
    "Knowledge Center": "ಜ್ಞಾನ ಕೇಂದ್ರ",
    "Government Schemes": "ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು",
    Home: "ಮುಖಪುಟ",
    "All India": "ಅಖಿಲ ಭಾರತ",
    "All districts": "ಎಲ್ಲಾ ಜಿಲ್ಲೆಗಳು",
    All: "ಎಲ್ಲಾ",
    Cereals: "ಧಾನ್ಯಗಳು",
    Pulses: "ಬೇಳೆಕಾಳುಗಳು",
    Oilseeds: "ಎಣ್ಣೆ ಕಾಳುಗಳು",
    "Cash Crops": "ವಾಣಿಜ್ಯ ಬೆಳೆಗಳು",
    Spices: "ಮಸಾಲೆ ಪದಾರ್ಥಗಳು",
    Vegetables: "ತರಕಾರಿಗಳು",
    Fruits: "ಹಣ್ಣುಗಳು",
    "Modal Price": "ಮಾದರಿ ಬೆಲೆ",
    Cancel: "ರದ್ದು",
    Save: "ಉಳಿಸಿ",
    Language: "ಭಾಷೆ",
  },
  मराठी: {
    "FARM INTELLIGENCE": "शेती बुद्धिमत्ता",
    Overview: "आढावा",
    "My Farm": "माझे शेत",
    "Crop Management": "पीक व्यवस्थापन",
    "Disease Detection": "रोग निदान",
    "Smart Weather": "स्मार्ट हवामान",
    "Market Prices": "बाजार भाव",
    "Global Market Prices": "बाजार भाव",
    "Soil Health": "माती आरोग्य",
    "AI Assistant": "AI सहाय्यक",
    "Farming Calendar": "शेती दिनदर्शिका",
    Community: "समुदाय",
    "Knowledge Center": "ज्ञान केंद्र",
    "Government Schemes": "सरकारी योजना",
    Home: "मुख्यपृष्ठ",
    "All India": "संपूर्ण भारत",
    "All districts": "सर्व जिल्हे",
    All: "सर्व",
    Cereals: "तृणधान्ये",
    Pulses: "कडधान्ये",
    Oilseeds: "तेलबिया",
    "Cash Crops": "नगदी पिके",
    Spices: "मसाले",
    Vegetables: "भाजीपाला",
    Fruits: "फळे",
    "Modal Price": "मॉडेल भाव",
    Cancel: "रद्द करा",
    Save: "जतन करा",
    Language: "भाषा",
  },
  Kiswahili: {
    "FARM INTELLIGENCE": "AKILI YA KILIMO",
    Overview: "Muhtasari",
    "My Farm": "Shamba Langu",
    "Crop Management": "Usimamizi wa Mazao",
    "Disease Detection": "Ugunduzi wa Magonjwa",
    "Smart Weather": "Hali ya Hewa",
    "Market Prices": "Bei za Soko",
    "Global Market Prices": "Bei za Soko",
    "Soil Health": "Afya ya Udongo",
    "AI Assistant": "Msaidizi wa AI",
    "Farming Calendar": "Kalenda ya Kilimo",
    Community: "Jamii",
    "Knowledge Center": "Kituo cha Maarifa",
    "Government Schemes": "Mipango ya Serikali",
    Home: "Nyumbani",
    "All India": "India Yote",
    "All districts": "Wilaya Zote",
    All: "Yote",
    Cereals: "Nafaka",
    Pulses: "Mikunde",
    Oilseeds: "Mbegu za Mafuta",
    "Cash Crops": "Mazao ya Biashara",
    Spices: "Viungo",
    Vegetables: "Mboga",
    Fruits: "Matunda",
    "Modal Price": "Bei ya Kawaida",
    Cancel: "Ghairi",
    Save: "Hifadhi",
    Language: "Lugha",
  },
};

const originalTextMap = new WeakMap<Text, string>();
const originalPlaceholderMap = new WeakMap<Element, string>();

const SKIP_TAGS = new Set([
  "SCRIPT",
  "STYLE",
  "CODE",
  "PRE",
  "TEXTAREA",
  "INPUT",
  "SELECT",
  "OPTION",
]);

export function translatePhrase(text: string, language: AppLanguage): string {
  if (language === "English") return text;
  const dict = DICTS[language];
  if (!dict) return text;
  const trimmed = text.trim();
  if (!trimmed) return text;
  const exact = dict[trimmed];
  if (exact) {
    return text.replace(trimmed, exact);
  }
  return text;
}

export function applyDomTranslation(language: AppLanguage, root: HTMLElement = document.body) {
  if (!root) return;

  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
    acceptNode(node) {
      const parent = node.parentElement;
      if (!parent || SKIP_TAGS.has(parent.tagName)) return NodeFilter.FILTER_REJECT;
      return NodeFilter.FILTER_ACCEPT;
    },
  });

  let current = walker.nextNode();
  while (current) {
    const textNode = current as Text;
    if (!originalTextMap.has(textNode)) {
      originalTextMap.set(textNode, textNode.nodeValue || "");
    }
    const orig = originalTextMap.get(textNode) || "";
    const next = language === "English" ? orig : translatePhrase(orig, language);
    if (textNode.nodeValue !== next) {
      textNode.nodeValue = next;
    }
    current = walker.nextNode();
  }

  const placeholders = root.querySelectorAll("input[placeholder], textarea[placeholder]");
  placeholders.forEach((el) => {
    if (!originalPlaceholderMap.has(el)) {
      originalPlaceholderMap.set(el, el.getAttribute("placeholder") || "");
    }
    const orig = originalPlaceholderMap.get(el) || "";
    const next = language === "English" ? orig : translatePhrase(orig, language);
    if (el.getAttribute("placeholder") !== next) {
      el.setAttribute("placeholder", next);
    }
  });
}
