export type AppLanguage = "English" | "తెలుగు" | "हिन्दी" | "தமிழ்" | "ಕನ್ನಡ" | "मराठी" | "Kiswahili";

export const LANGUAGE_OPTIONS: {
  value: AppLanguage;
  short: string;
  label: string;
  locale: string;
  htmlLang: string;
}[] = [
  { value: "English", short: "EN", label: "English", locale: "en-IN", htmlLang: "en" },
  { value: "తెలుగు", short: "TE", label: "తెలుగు (Telugu)", locale: "te-IN", htmlLang: "te" },
  { value: "हिन्दी", short: "HI", label: "हिन्दी (Hindi)", locale: "hi-IN", htmlLang: "hi" },
  { value: "தமிழ்", short: "TA", label: "தமிழ் (Tamil)", locale: "ta-IN", htmlLang: "ta" },
  { value: "ಕನ್ನಡ", short: "KN", label: "ಕನ್ನಡ (Kannada)", locale: "kn-IN", htmlLang: "kn" },
  { value: "मराठी", short: "MR", label: "मराठी (Marathi)", locale: "mr-IN", htmlLang: "mr" },
  { value: "Kiswahili", short: "SW", label: "Kiswahili", locale: "sw-KE", htmlLang: "sw" },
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
type PatternRule = [RegExp, (...args: string[]) => string];

// Exact UI phrase dictionary: English -> translated string
const DICTS: Record<Exclude<AppLanguage, "English">, LangDict> = {
  తెలుగు: {
    // Public & Auth
    "Empowering Farmers. Growing a Smarter World.": "రైతులకు శక్తి. తెలివైన ప్రపంచాన్ని పెంచుదాం.",
    "Technology rooted in purpose": "లక్ష్యంతో కూడిన సాంకేతికత",
    "Building a resilient agricultural future for every farmer, everywhere.":
      "ప్రతి రైతు కోసం బలమైన వ్యవసాయ భవిష్యత్తును నిర్మిస్తున్నాం.",
    "Intelligence for every acre": "ప్రతి ఎకరాకు మేధస్సు",
    "One connected platform to understand, manage, and grow your farm.":
      "మీ పొలాన్ని అర్థం చేసుకోవడానికి, నిర్వహించడానికి ఒకే వేదిక.",
    "Let’s grow together": "కలిసి పెరుగుదాం",
    "Our global agriculture support team is ready to help.":
      "మా వ్యవసాయ సహాయక బృందం మీకు సహాయం చేయడానికి సిద్ధంగా ఉంది.",
    "Welcome back": "మళ్ళీ స్వాగతం",
    "Sign in to continue to your farm intelligence center.": "మీ వ్యవసాయ మేధస్సు కేంద్రానికి లాగిన్ అవ్వండి.",
    "Create your account": "మీ ఖాతాను సృష్టించండి",
    "Join over 2.4 million farmers growing smarter.": "తెలివిగా సాగు చేస్తున్న 24 లక్షల మంది రైతులతో చేరండి.",
    "Set up your farm": "మీ పొలాన్ని సెటప్ చేయండి",
    "Tell us a little about your operation for tailored insights.":
      "మీ పొలానికి సరిపడా సూచనల కోసం కొంత సమాచారం ఇవ్వండి.",
    "Log in": "లాగిన్",
    Login: "లాగిన్",
    "Get started": "ప్రారంభించండి",
    "Get Started": "ప్రారంభించండి",
    About: "గురించి",
    Features: "ఫీచర్లు",
    Contact: "సంప్రదించండి",
    Home: "హోమ్",
    "Forgot password?": "పాస్‌వర్డ్ మర్చిపోయారా?",
    "Sign in": "సైన్ ఇన్",
    "Create account": "ఖాతా సృష్టించండి",
    "Full name": "పూర్తి పేరు",
    Email: "ఈమెయిల్",
    "Phone number": "ఫోన్ నంబర్",
    Password: "పాస్‌వర్డ్",
    Country: "దేశం",
    // Nav & Shell
    "FARM INTELLIGENCE": "వ్యవసాయ మేధస్సు",
    ADMINISTRATION: "పరిపాలన",
    Overview: "సమీక్ష",
    "My Farm": "నా పొలం",
    "My Farms": "నా పొలాలు",
    "Crop Management": "పంట నిర్వహణ",
    "Disease Detection": "వ్యాధి నిర్ధారణ",
    "AI Disease Detection": "AI వ్యాధి నిర్ధారణ",
    "Smart Weather": "స్మార్ట్ వాతావరణం",
    "Market Prices": "మార్కెట్ ధరలు",
    "Global Market Prices": "ప్రపంచ & భారత మార్కెట్ ధరలు",
    "Soil Health": "నేల ఆరోగ్యం",
    "AI Assistant": "AI సహాయకుడు",
    "Mitra AI Assistant": "మిత్ర AI సహాయకుడు",
    "Farming Calendar": "వ్యవసాయ క్యాలెండర్",
    Community: "సమాజం",
    "Farmer Community": "రైతు సమాజం",
    "Knowledge Center": "జ్ఞాన కేంద్రం",
    "Government Schemes": "ప్రభుత్వ పథకాలు",
    "Admin Overview": "అడ్మిన్ సమీక్ష",
    "Platform Overview": "ప్లాట్‌ఫారమ్ సమీక్ష",
    "User Management": "వినియోగదారుల నిర్వహణ",
    "Content Management": "కంటెంట్ నిర్వహణ",
    "Platform Analytics": "ప్లాట్‌ఫారమ్ విశ్లేషణలు",
    "Mitra Pro": "మిత్ర ప్రో",
    "Unlock deeper farm insights": "లోతైన వ్యవసాయ సమాచారాన్ని పొందండి",
    "Admin portal": "అడ్మిన్ పోర్టల్",
    "Farmer view": "రైతు వీక్షణ",
    "System healthy": "సిస్టమ్ బాగుంది",
    "All services operational": "అన్ని సేవలు పనిచేస్తున్నాయి",
    Account: "ఖాతా",
    "No farm configured": "పొలం సెటప్ కాలేదు",
    "Search farms, crops, or ask Mitra...": "పొలాలు, పంటలు వెతకండి లేదా మిత్రను అడగండి...",
    // Page Subtitles
    "Here’s what is happening across your farms today.": "ఈరోజు మీ పొలాలలో జరుగుతున్నవి ఇక్కడ ఉన్నాయి.",
    "Monitor and manage your agricultural operations.": "మీ వ్యవసాయ పనులను పర్యవేక్షించండి.",
    "Track every crop from planting through harvest.": "విత్తనం నుండి కోత వరకు ప్రతి పంటను ట్రాక్ చేయండి.",
    "Identify crop stress and disease in seconds.": "క్షణాలలో పంట ఒత్తిడి మరియు వ్యాధులను గుర్తించండి.",
    "Hyperlocal forecasts designed for farming decisions.": "వ్యవసాయ నిర్ణయాల కోసం ఖచ్చితమైన వాతావరణ అంచనాలు.",
    "Real-time crop intelligence across 42 countries.": "42 దేశాలలో రియల్-టైమ్ పంట మార్కెట్ సమాచారం.",
    "Understand the foundation of every healthy harvest.": "ప్రతి ఆరోగ్యకరమైన పంటకు నేల ఆరోగ్యమే పునాది.",
    "Your personal agronomist, available around the clock.":
      "మీ వ్యక్తిగత వ్యవసాయ నిపుణుడు, ఎల్లప్పుడూ అందుబాటులో.",
    "Plan and manage every field activity.": "ప్రతి పొలం పనిని ప్లాన్ చేసి నిర్వహించండి.",
    "Important updates across your farm and markets.": "మీ పొలం మరియు మార్కెట్ల ముఖ్యమైన అప్‌డేట్‌లు.",
    "Learn and share with growers around the world.": "ప్రపంచవ్యాప్తంగా ఉన్న రైతులతో నేర్చుకుని పంచుకోండి.",
    "Your farming identity and community contributions.": "మీ వ్యవసాయ గుర్తింపు మరియు సమాజ సహకారం.",
    "Discover subsidies, loans, and support you qualify for.":
      "మీకు అర్హత ఉన్న సబ్సిడీలు, రుణాలు తెలుసుకోండి.",
    "Practical expertise for better farming.": "మెరుగైన సాగు కోసం ఆచరణాత్మక జ్ఞానం.",
    "Global operations and ecosystem health.": "ప్రపంచ కార్యకలాపాలు మరియు సిస్టమ్ స్థితి.",
    "Manage farmers, experts, and organizations.": "రైతులు, నిపుణులు మరియు సంస్థలను నిర్వహించండి.",
    "Publish and moderate trusted agricultural information.": "నమ్మకమైన వ్యవసాయ సమాచారాన్ని ప్రచురించండి.",
    "Understand growth, engagement, and product impact.": "వృద్ధి మరియు వినియోగదారుల ప్రభావాన్ని తెలుసుకోండి.",
    // Common Labels & Status
    "Loading...": "లోడ్ అవుతోంది...",
    "Regional feed": "ప్రాంతీయ ఫీడ్",
    "All-India APMC Reference Feed": "అఖిల భారత APMC రిఫరెన్స్ ఫీడ్",
    "Agmarknet Live (data.gov.in)": "అగ్‌మార్క్‌నెట్ లైవ్ (data.gov.in)",
    "ExchangeRate-API Live": "ఎక్స్ఛేంజ్ రేట్ API లైవ్",
    "No pathogen detected": "ఎలాంటి వ్యాధి కనిపించలేదు",
    "Review treatment plan": "చికిత్స ప్రణాళికను సమీక్షించండి",
    "Across scan history": "స్కాన్ చరిత్ర అంతటా",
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
    "Modal:": "మోడల్:",
    "Range:": "పరిధి:",
    "MSP:": "కనీస మద్దతు ధర:",
    MSP: "కనీస మద్దతు ధర",
    "Above MSP": "MSP కంటే ఎక్కువ",
    "Below MSP": "MSP కంటే తక్కువ",
    quintal: "క్వింటాల్",
    "/ quintal": "/ క్వింటాల్",
    "per quintal": "క్వింటాల్‌కు",
    Change: "మార్పు",
    Trend: "ధోరణి",
    "Search crop, variety, district, mandi...": "పంట, రకం, జిల్లా, మండి వెతకండి...",
    // Actions & Misc
    Cancel: "రద్దు చేయండి",
    Save: "సేవ్ చేయండి",
    "Create alert": "అలర్ట్ సృష్టించండి",
    "Sign out": "సైన్ అవుట్",
    Profile: "ప్రొఫైల్",
    "Farmer Profile": "రైతు ప్రొఫైల్",
    Settings: "సెట్టింగ్‌లు",
    Notifications: "నోటిఫికేషన్లు",
    "Mark all read": "అన్నీ చదివినట్లు గుర్తించండి",
    Today: "ఈరోజు",
    Tomorrow: "రేపు",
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
    // Public & Auth
    "Empowering Farmers. Growing a Smarter World.":
      "किसानों को सशक्त बनाना। एक स्मार्ट दुनिया का निर्माण।",
    "Technology rooted in purpose": "उद्देश्य से जुड़ी तकनीक",
    "Building a resilient agricultural future for every farmer, everywhere.":
      "हर किसान के लिए एक मजबूत कृषि भविष्य का निर्माण।",
    "Intelligence for every acre": "हर एकड़ के लिए बुद्धिमत्ता",
    "One connected platform to understand, manage, and grow your farm.":
      "अपने खेत को समझने और प्रबंधित करने के लिए एक ही मंच।",
    "Let’s grow together": "आइए साथ बढ़ें",
    "Our global agriculture support team is ready to help.":
      "हमारी कृषि सहायता टीम आपकी मदद के लिए तैयार है।",
    "Welcome back": "वापसी पर स्वागत है",
    "Sign in to continue to your farm intelligence center.":
      "अपने कृषि केंद्र में जारी रखने के लिए साइन इन करें।",
    "Create your account": "अपना खाता बनाएं",
    "Join over 2.4 million farmers growing smarter.": "24 लाख से अधिक किसानों से जुड़ें।",
    "Set up your farm": "अपना खेत सेट करें",
    "Tell us a little about your operation for tailored insights.":
      "बेहतर सुझावों के लिए अपने खेत के बारे में बताएं।",
    "Log in": "लॉग इन",
    Login: "लॉग इन",
    "Get started": "शुरू करें",
    "Get Started": "शुरू करें",
    About: "हमारे बारे में",
    Features: "विशेषताएं",
    Contact: "संपर्क",
    Home: "होम",
    "Forgot password?": "पासवर्ड भूल गए?",
    "Sign in": "साइन इन",
    "Create account": "खाता बनाएं",
    "Full name": "पूरा नाम",
    Email: "ईमेल",
    "Phone number": "फ़ोन नंबर",
    Password: "पासवर्ड",
    Country: "देश",
    // Nav & Shell
    "FARM INTELLIGENCE": "कृषि बुद्धिमत्ता",
    ADMINISTRATION: "प्रशासन",
    Overview: "सारांश",
    "My Farm": "मेरा खेत",
    "My Farms": "मेरे खेत",
    "Crop Management": "फसल प्रबंधन",
    "Disease Detection": "रोग पहचान",
    "AI Disease Detection": "AI रोग पहचान",
    "Smart Weather": "स्मार्ट मौसम",
    "Market Prices": "मंडी भाव",
    "Global Market Prices": "भारत व वैश्विक मंडी भाव",
    "Soil Health": "मिट्टी स्वास्थ्य",
    "AI Assistant": "AI सहायक",
    "Mitra AI Assistant": "मित्र AI सहायक",
    "Farming Calendar": "कृषि कैलेंडर",
    Community: "समुदाय",
    "Farmer Community": "किसान समुदाय",
    "Knowledge Center": "ज्ञान केंद्र",
    "Government Schemes": "सरकारी योजनाएं",
    "Admin Overview": "एडमिन सारांश",
    "Platform Overview": "प्लेटफ़ॉर्म सारांश",
    "User Management": "उपयोगकर्ता प्रबंधन",
    "Content Management": "सामग्री प्रबंधन",
    "Platform Analytics": "प्लेटफ़ॉर्म विश्लेषण",
    "Mitra Pro": "मित्र प्रो",
    "Unlock deeper farm insights": "गहरी कृषि जानकारी पाएं",
    "Admin portal": "एडमिन पोर्टल",
    "Farmer view": "किसान दृश्य",
    "System healthy": "सिस्टम स्वस्थ",
    "All services operational": "सभी सेवाएं चालू हैं",
    Account: "खाता",
    "No farm configured": "खेत सेट नहीं है",
    "Search farms, crops, or ask Mitra...": "खेत, फसल खोजें या मित्र से पूछें...",
    // Page Subtitles
    "Here’s what is happening across your farms today.": "आज आपके खेतों में जो हो रहा है, वह यहां है।",
    "Monitor and manage your agricultural operations.": "अपने कृषि कार्यों की निगरानी और प्रबंधन करें।",
    "Track every crop from planting through harvest.": "बुवाई से कटाई तक हर फसल को ट्रैक करें।",
    "Identify crop stress and disease in seconds.": "कुछ सेकंड में फसल के रोग और तनाव की पहचान करें।",
    "Hyperlocal forecasts designed for farming decisions.": "खेती के फैसलों के लिए सटीक मौसम पूर्वानुमान।",
    "Real-time crop intelligence across 42 countries.": "42 देशों में रीयल-टाइम फसल मंडी जानकारी।",
    "Understand the foundation of every healthy harvest.": "हर स्वस्थ फसल की नींव मिट्टी स्वास्थ्य है।",
    "Your personal agronomist, available around the clock.":
      "आपके व्यक्तिगत कृषि विशेषज्ञ, चौबीसों घंटे उपलब्ध।",
    "Plan and manage every field activity.": "हर खेत गतिविधि की योजना बनाएं और प्रबंधित करें।",
    "Important updates across your farm and markets.": "आपके खेत और मंडियों के महत्वपूर्ण अपडेट।",
    "Learn and share with growers around the world.": "दुनिया भर के किसानों से सीखें और साझा करें।",
    "Your farming identity and community contributions.": "आपकी कृषि पहचान और सामुदायिक योगदान।",
    "Discover subsidies, loans, and support you qualify for.": "सरकारी सब्सिडी, ऋण और सहायता जानें।",
    "Practical expertise for better farming.": "बेहतर खेती के लिए व्यावहारिक ज्ञान।",
    "Global operations and ecosystem health.": "वैश्विक संचालन और सिस्टम स्थिति।",
    "Manage farmers, experts, and organizations.": "किसानों, विशेषज्ञों और संगठनों का प्रबंधन करें।",
    "Publish and moderate trusted agricultural information.": "विश्वसनीय कृषि जानकारी प्रकाशित करें।",
    "Understand growth, engagement, and product impact.": "विकास और उपयोगकर्ता प्रभाव समझें।",
    // Common Labels & Status
    "Loading...": "लोड हो रहा है...",
    "Regional feed": "क्षेत्रीय फ़ीड",
    "All-India APMC Reference Feed": "अखिल भारतीय APMC संदर्भ फ़ीड",
    "Agmarknet Live (data.gov.in)": "एगमार्कनेट लाइव (data.gov.in)",
    "ExchangeRate-API Live": "एक्सचेंज रेट API लाइव",
    "No pathogen detected": "कोई रोग नहीं मिला",
    "Review treatment plan": "उपचार योजना देखें",
    "Across scan history": "स्कैन इतिहास में",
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
    "Modal:": "मॉडल:",
    "Range:": "सीमा:",
    "MSP:": "न्यूनतम समर्थन मूल्य:",
    MSP: "न्यूनतम समर्थन मूल्य",
    "Above MSP": "MSP से ऊपर",
    "Below MSP": "MSP से नीचे",
    quintal: "क्विंटल",
    "/ quintal": "/ क्विंटल",
    "per quintal": "प्रति क्विंटल",
    Change: "बदलाव",
    Trend: "रुझान",
    "Search crop, variety, district, mandi...": "फसल, किस्म, जिला, मंडी खोजें...",
    // Actions & Misc
    Cancel: "रद्द करें",
    Save: "सहेजें",
    "Create alert": "अलर्ट बनाएं",
    "Sign out": "साइन आउट",
    Profile: "प्रोफ़ाइल",
    "Farmer Profile": "किसान प्रोफ़ाइल",
    Settings: "सेटिंग्स",
    Notifications: "सूचनाएं",
    "Mark all read": "सभी पढ़ा हुआ चिह्नित करें",
    Today: "आज",
    Tomorrow: "कल",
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
    "My Farms": "என் பண்ணைகள்",
    "Crop Management": "பயிர் மேலாண்மை",
    "Disease Detection": "நோய் கண்டறிதல்",
    "AI Disease Detection": "AI நோய் கண்டறிதல்",
    "Smart Weather": "ஸ்மார்ட் வானிலை",
    "Market Prices": "சந்தை விலைகள்",
    "Global Market Prices": "உலகளாவிய & இந்திய சந்தை விலைகள்",
    "Real-time crop intelligence across 42 countries.": "42 நாடுகளின் நேரடி சந்தை தகவல்கள்.",
    "Soil Health": "மண் வளம்",
    "AI Assistant": "AI உதவியாளர்",
    "Farming Calendar": "வேளாண் நாட்காட்டி",
    Community: "சமூகம்",
    "Knowledge Center": "அறிவு மையம்",
    "Government Schemes": "அரசு திட்டங்கள்",
    Home: "முகப்பு",
    About: "பற்றி",
    Features: "அம்சங்கள்",
    Contact: "தொடர்பு",
    "Log in": "உள்நுழைக",
    "Get started": "தொடங்குக",
    "Market index": "சந்தை குறியீடு",
    "Crops tracked": "கண்காணிக்கப்படும் பயிர்கள்",
    Markets: "சந்தைகள்",
    "Price alerts": "விலை எச்சரிக்கைகள்",
    "Price movement": "விலை மாற்றம்",
    "Top movers": "முக்கிய மாற்றங்கள்",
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
    "Loading...": "ஏற்றுகிறது...",
    Cancel: "ரத்து செய்",
    Save: "சேமி",
    Language: "மொழி",
    Account: "கணக்கு",
  },
  ಕನ್ನಡ: {
    "FARM INTELLIGENCE": "ಕೃಷಿ ಬುದ್ಧಿಮತ್ತೆ",
    Overview: "ಅವಲೋಕನ",
    "My Farm": "ನನ್ನ ಕೃಷಿಭೂಮಿ",
    "My Farms": "ನನ್ನ ಕೃಷಿಭೂಮಿಗಳು",
    "Crop Management": "ಬೆಳೆ ನಿರ್ವಹಣೆ",
    "Disease Detection": "ರೋಗ ಪತ್ತೆ",
    "AI Disease Detection": "AI ರೋಗ ಪತ್ತೆ",
    "Smart Weather": "ಸ್ಮಾರ್ಟ್ ಹವಾಮಾನ",
    "Market Prices": "ಮಾರುಕಟ್ಟೆ ಬೆಲೆಗಳು",
    "Global Market Prices": "ಮಾರುಕಟ್ಟೆ ಬೆಲೆಗಳು",
    "Real-time crop intelligence across 42 countries.": "42 ದೇಶಗಳ ನೈಜ ಸಮಯದ ಬೆಳೆ ಮಾಹಿತಿ.",
    "Soil Health": "ಮಣ್ಣಿನ ಆರೋಗ್ಯ",
    "AI Assistant": "AI ಸಹಾಯಕ",
    "Farming Calendar": "ಕೃಷಿ ಕ್ಯಾಲೆಂಡರ್",
    Community: "ಸಮುದಾಯ",
    "Knowledge Center": "ಜ್ಞಾನ ಕೇಂದ್ರ",
    "Government Schemes": "ಸರ್ಕಾರಿ ಯೋಜನೆಗಳು",
    Home: "ಮುಖಪುಟ",
    About: "ಕುರಿತು",
    Features: "ವೈಶಿಷ್ಟ್ಯಗಳು",
    Contact: "ಸಂಪರ್ಕಿಸಿ",
    "Log in": "ಲಾಗಿನ್",
    "Get started": "ಪ್ರಾರಂಭಿಸಿ",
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
    "Loading...": "ಲೋಡ್ ಆಗುತ್ತಿದೆ...",
    Cancel: "ರದ್ದು",
    Save: "ಉಳಿಸಿ",
    Language: "ಭಾಷೆ",
    Account: "ಖಾತೆ",
  },
  मराठी: {
    "FARM INTELLIGENCE": "शेती बुद्धिमत्ता",
    Overview: "आढावा",
    "My Farm": "माझे शेत",
    "My Farms": "माझी शेते",
    "Crop Management": "पीक व्यवस्थापन",
    "Disease Detection": "रोग निदान",
    "AI Disease Detection": "AI रोग निदान",
    "Smart Weather": "स्मार्ट हवामान",
    "Market Prices": "बाजार भाव",
    "Global Market Prices": "बाजार भाव",
    "Real-time crop intelligence across 42 countries.": "42 देशांमधील थेट पीक बाजार माहिती.",
    "Soil Health": "माती आरोग्य",
    "AI Assistant": "AI सहाय्यक",
    "Farming Calendar": "शेती दिनदर्शिका",
    Community: "समुदाय",
    "Knowledge Center": "ज्ञान केंद्र",
    "Government Schemes": "सरकारी योजना",
    Home: "मुख्यपृष्ठ",
    About: "बद्दल",
    Features: "वैशिष्ट्ये",
    Contact: "संपर्क",
    "Log in": "लॉग इन",
    "Get started": "सुरू करा",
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
    "Loading...": "लोड होत आहे...",
    Cancel: "रद्द करा",
    Save: "जतन करा",
    Language: "भाषा",
    Account: "खाते",
  },
  Kiswahili: {
    "FARM INTELLIGENCE": "AKILI YA KILIMO",
    Overview: "Muhtasari",
    "My Farm": "Shamba Langu",
    "My Farms": "Mashamba Yangu",
    "Crop Management": "Usimamizi wa Mazao",
    "Disease Detection": "Ugunduzi wa Magonjwa",
    "AI Disease Detection": "Ugunduzi wa Magonjwa wa AI",
    "Smart Weather": "Hali ya Hewa",
    "Market Prices": "Bei za Soko",
    "Global Market Prices": "Bei za Soko",
    "Real-time crop intelligence across 42 countries.": "Taarifa za masoko katika nchi 42.",
    "Soil Health": "Afya ya Udongo",
    "AI Assistant": "Msaidizi wa AI",
    "Farming Calendar": "Kalenda ya Kilimo",
    Community: "Jamii",
    "Knowledge Center": "Kituo cha Maarifa",
    "Government Schemes": "Mipango ya Serikali",
    Home: "Nyumbani",
    About: "Kuhusu",
    Features: "Vipengele",
    Contact: "Wasiliana",
    "Log in": "Ingia",
    "Get started": "Anza",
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
    "Loading...": "Inapakia...",
    Cancel: "Ghairi",
    Save: "Hifadhi",
    Language: "Lugha",
    Account: "Akaunti",
  },
};

// Dynamic pattern rules for strings containing live numbers/names
const PATTERN_RULES: Record<Exclude<AppLanguage, "English">, PatternRule[]> = {
  తెలుగు: [
    [/^Market prices \((\d+) crops · (.+)\)$/, (n, loc) => `మార్కెట్ ధరలు (${n} పంటలు · ${loc})`],
    [/^(\d+) triggered today$/, (n) => `ఈరోజు ${n} ట్రిగ్గర్ అయ్యాయి`],
    [/^View previous reports \((\d+)\)$/, (n) => `మునుపటి నివేదికలు (${n})`],
    [/^Across (\d+) markets$/, (n) => `${n} మార్కెట్లలో`],
    [/^Good morning, (.+)$/, (name) => `శుభోదయం, ${name}`],
    [/^Good afternoon, (.+)$/, (name) => `శుభ మధ్యాహ్నం, ${name}`],
    [/^Good evening, (.+)$/, (name) => `శుభ సాయంత్రం, ${name}`],
    [/^Variety: (.+)$/, (v) => `రకం: ${v}`],
    [/^Updated: (.+)$/, (d) => `అప్‌డేట్: ${d}`],
    [/^Language switched to (.+)$/, (l) => `భాష ${l} కు మార్చబడింది`],
    [/^(.+) \(Above MSP\)$/, (p) => `${p} (MSP కంటే ఎక్కువ)`],
    [/^(.+) \(Below MSP\)$/, (p) => `${p} (MSP కంటే తక్కువ)`],
  ],
  हिन्दी: [
    [/^Market prices \((\d+) crops · (.+)\)$/, (n, loc) => `मंडी भाव (${n} फसलें · ${loc})`],
    [/^(\d+) triggered today$/, (n) => `आज ${n} ट्रिगर हुए`],
    [/^View previous reports \((\d+)\)$/, (n) => `पिछली रिपोर्ट देखें (${n})`],
    [/^Across (\d+) markets$/, (n) => `${n} मंडियों में`],
    [/^Good morning, (.+)$/, (name) => `सुप्रभात, ${name}`],
    [/^Good afternoon, (.+)$/, (name) => `शुभ दोपहर, ${name}`],
    [/^Good evening, (.+)$/, (name) => `शुभ संध्या, ${name}`],
    [/^Variety: (.+)$/, (v) => `किस्म: ${v}`],
    [/^Updated: (.+)$/, (d) => `अपडेट: ${d}`],
    [/^Language switched to (.+)$/, (l) => `भाषा ${l} में बदल दी गई`],
    [/^(.+) \(Above MSP\)$/, (p) => `${p} (MSP से ऊपर)`],
    [/^(.+) \(Below MSP\)$/, (p) => `${p} (MSP से नीचे)`],
  ],
  தமிழ்: [
    [/^Market prices \((\d+) crops · (.+)\)$/, (n, loc) => `சந்தை விலைகள் (${n} பயிர்கள் · ${loc})`],
    [/^(\d+) triggered today$/, (n) => `இன்று ${n} தூண்டப்பட்டன`],
    [/^Language switched to (.+)$/, (l) => `மொழி ${l} ஆக மாற்றப்பட்டது`],
  ],
  ಕನ್ನಡ: [
    [/^Market prices \((\d+) crops · (.+)\)$/, (n, loc) => `ಮಾರುಕಟ್ಟೆ ಬೆಲೆಗಳು (${n} ಬೆಳೆಗಳು · ${loc})`],
    [/^(\d+) triggered today$/, (n) => `ಇಂದು ${n} ಟ್ರಿಗರ್ ಆಗಿವೆ`],
    [/^Language switched to (.+)$/, (l) => `ಭಾಷೆಯನ್ನು ${l} ಗೆ ಬದಲಾಯಿಸಲಾಗಿದೆ`],
  ],
  मराठी: [
    [/^Market prices \((\d+) crops · (.+)\)$/, (n, loc) => `बाजार भाव (${n} पिके · ${loc})`],
    [/^(\d+) triggered today$/, (n) => `आज ${n} ट्रिगर झाले`],
    [/^Language switched to (.+)$/, (l) => `भाषा ${l} मध्ये बदलली आहे`],
  ],
  Kiswahili: [
    [/^Market prices \((\d+) crops · (.+)\)$/, (n, loc) => `Bei za soko (${n} mazao · ${loc})`],
    [/^(\d+) triggered today$/, (n) => `${n} zimeanzishwa leo`],
    [/^Language switched to (.+)$/, (l) => `Lugha imebadilishwa kuwa ${l}`],
  ],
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

  const patterns = PATTERN_RULES[language];
  if (patterns) {
    for (const [regex, formatter] of patterns) {
      const m = trimmed.match(regex);
      if (m) {
        return text.replace(trimmed, formatter(...m.slice(1)));
      }
    }
  }

  return text;
}

export function applyDomTranslation(language: AppLanguage, root: HTMLElement = document.body) {
  if (!root) return;

  const opt = LANGUAGE_OPTIONS.find((o) => o.value === language);
  if (opt && document.documentElement.lang !== opt.htmlLang) {
    document.documentElement.lang = opt.htmlLang;
  }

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
