"""All-India APMC / Agmarknet state, district, and commodity reference catalog.

Provides comprehensive coverage of Indian agricultural states, major APMC mandis,
crop categories (Cereals, Pulses, Oilseeds, Cash Crops, Spices, Vegetables, Fruits),
reference MSP benchmarks, and state/district-aware modal/min/max pricing used when
live `data.gov.in` Agmarknet API access is unavailable or unconfigured.
"""

from datetime import datetime
import hashlib
from typing import Optional

# State -> list of (district, primary APMC market name, regional price factor)
INDIA_STATES_MARKETS: dict[str, list[tuple[str, str, float]]] = {
    "Andhra Pradesh": [
        ("Guntur", "Guntur Mirchi & APMC Yard", 1.03),
        ("Vijayawada", "Vijayawada Gollapudi Market", 1.01),
        ("Kurnool", "Kurnool Adoni APMC Yard", 0.99),
        ("Visakhapatnam", "Visakhapatnam Anakapalle Mandi", 1.04),
        ("Tirupati", "Tirupati Chittoor APMC", 1.02),
        ("Rajamahendravaram", "East Godavari APMC Yard", 1.00),
    ],
    "Telangana": [
        ("Warangal", "Warangal Enumamula APMC", 1.00),
        ("Hyderabad", "Hyderabad Bowenpally Market", 1.05),
        ("Karimnagar", "Karimnagar APMC Market", 0.99),
        ("Nalgonda", "Nalgonda Suryapet APMC", 0.98),
        ("Nizamabad", "Nizamabad Turmeric Market", 1.02),
        ("Khammam", "Khammam Chilli & Cotton Yard", 1.01),
    ],
    "Maharashtra": [
        ("Nashik", "Lasalgaon & Nashik APMC", 1.04),
        ("Pune", "Pune Gultekdi Market Yard", 1.06),
        ("Nagpur", "Nagpur Kalamna APMC", 1.00),
        ("Aurangabad", "Chh. Sambhajinagar APMC", 0.98),
        ("Latur", "Latur Pulses APMC Yard", 1.02),
        ("Kolhapur", "Kolhapur Shahupuri Mandi", 1.03),
    ],
    "Karnataka": [
        ("Bengaluru", "Bengaluru Yeshwanthpur APMC", 1.07),
        ("Hubballi", "Hubballi Amargol APMC", 1.00),
        ("Mysuru", "Mysuru Bandipalya Market", 1.02),
        ("Belagavi", "Belagavi APMC Yard", 0.99),
        ("Raichur", "Raichur Grain Market", 0.98),
        ("Shivamogga", "Shivamogga Spice & Grain Yard", 1.01),
    ],
    "Tamil Nadu": [
        ("Chennai", "Chennai Koyambedu Market", 1.08),
        ("Coimbatore", "Coimbatore Uzhavar Sandhai", 1.03),
        ("Madurai", "Madurai Mattuthavani Market", 1.01),
        ("Salem", "Salem Shevapet APMC", 1.00),
        ("Thanjavur", "Thanjavur Paddy Market", 0.99),
        ("Erode", "Erode Turmeric Regulated Market", 1.04),
    ],
    "Punjab": [
        ("Ludhiana", "Ludhiana Grain Market", 1.02),
        ("Amritsar", "Amritsar Bhagtanwala Mandi", 1.03),
        ("Jalandhar", "Jalandhar Maqsudan Mandi", 1.01),
        ("Patiala", "Patiala Anaj Mandi", 1.00),
        ("Bathinda", "Bathinda Cotton & Wheat Mandi", 0.99),
    ],
    "Haryana": [
        ("Karnal", "Karnal Basmati Anaj Mandi", 1.03),
        ("Gurugram", "Gurugram Khandsa Mandi", 1.07),
        ("Hisar", "Hisar New Grain Market", 0.99),
        ("Ambala", "Ambala City Anaj Mandi", 1.01),
        ("Rohtak", "Rohtak APMC Market", 1.00),
    ],
    "Uttar Pradesh": [
        ("Lucknow", "Lucknow Dubagga Mandi", 1.02),
        ("Kanpur", "Kanpur Naubasta Anaj Mandi", 1.00),
        ("Varanasi", "Varanasi Paharia Mandi", 1.01),
        ("Agra", "Agra Sikandra Mandi", 0.99),
        ("Meerut", "Meerut Naveen Mandi", 1.03),
        ("Prayagraj", "Prayagraj Mundera Mandi", 0.98),
    ],
    "Madhya Pradesh": [
        ("Indore", "Indore Choithram Mandi", 1.02),
        ("Bhopal", "Bhopal Karond Anaj Mandi", 1.00),
        ("Ujjain", "Ujjain Soybean & Wheat Mandi", 1.01),
        ("Jabalpur", "Jabalpur Vijay Nagar Mandi", 0.98),
        ("Neemuch", "Neemuch Spice & Grain Mandi", 1.03),
    ],
    "Gujarat": [
        ("Ahmedabad", "Ahmedabad Jamalpur APMC", 1.04),
        ("Rajkot", "Rajkot Bedi APMC Market", 1.01),
        ("Surat", "Surat Sardar Market", 1.05),
        ("Unjha", "Unjha Spice APMC Market", 1.06),
        ("Junagadh", "Junagadh Groundnut APMC", 1.00),
    ],
    "Rajasthan": [
        ("Jaipur", "Jaipur Muhana Mandi", 1.03),
        ("Kota", "Kota Bhamashah Krishi Mandi", 1.00),
        ("Jodhpur", "Jodhpur Mandore Mandi", 0.99),
        ("Alwar", "Alwar Mustard & Onion Mandi", 1.01),
        ("Bikaner", "Bikaner Grain Mandi", 0.98),
    ],
    "West Bengal": [
        ("Kolkata", "Kolkata Koley & Sealdah Market", 1.06),
        ("Siliguri", "Siliguri Regulated Market", 1.02),
        ("Burdwan", "Purba Bardhaman Rice Mandi", 0.98),
        ("Hooghly", "Hooghly Potato & Veg Market", 0.99),
    ],
    "Bihar": [
        ("Patna", "Patna Bazar Samiti Mandi", 1.01),
        ("Muzaffarpur", "Muzaffarpur Fruit & Grain Yard", 0.99),
        ("Gaya", "Gaya Chandauti APMC", 0.98),
        ("Bhagalpur", "Bhagalpur Maize & Silk Mandi", 0.97),
    ],
    "Odisha": [
        ("Bhubaneswar", "Bhubaneswar Aiginia Mandi", 1.01),
        ("Cuttack", "Cuttack Malgodown Market", 1.00),
        ("Sambalpur", "Sambalpur Paddy Yard", 0.97),
        ("Berhampur", "Berhampur Veg & Grain Mandi", 0.99),
    ],
    "Kerala": [
        ("Kochi", "Ernakulam Market Yard", 1.07),
        ("Kozhikode", "Kozhikode Spice Market", 1.05),
        ("Thrissur", "Thrissur Sakthan Market", 1.04),
        ("Kottayam", "Kottayam Plantation Mandi", 1.06),
    ],
    "Assam": [
        ("Guwahati", "Guwahati Pamohi Market", 1.03),
        ("Jorhat", "Jorhat Regulated Market", 0.99),
        ("Silchar", "Silchar Cachar Mandi", 1.00),
    ],
    "Chhattisgarh": [
        ("Raipur", "Raipur Dumartarai Mandi", 0.99),
        ("Bilaspur", "Bilaspur Tifra Krishi Mandi", 0.97),
        ("Durg", "Durg Krishi Upaj Mandi", 0.98),
    ],
    "Jharkhand": [
        ("Ranchi", "Ranchi Pandara Bazar Samiti", 1.01),
        ("Jamshedpur", "Jamshedpur Parsudih Mandi", 1.02),
        ("Dhanbad", "Dhanbad Barwadda Mandi", 0.99),
    ],
    "Uttarakhand": [
        ("Dehradun", "Dehradun Niranjanpur Mandi", 1.04),
        ("Haldwani", "Haldwani Fruit & Veg Mandi", 1.01),
        ("Haridwar", "Haridwar Jwalapur Mandi", 1.00),
    ],
    "Himachal Pradesh": [
        ("Shimla", "Shimla Dhalli Apple Mandi", 1.06),
        ("Solan", "Solan Vegetable APMC", 1.02),
        ("Kangra", "Kangra Grain & Veg Yard", 1.00),
    ],
    "Delhi": [
        ("New Delhi", "Azadpur Mandi (Asia Largest)", 1.08),
        ("Narela", "Narela Anaj Mandi", 1.04),
    ],
    "Goa": [
        ("Panaji", "Mapusa Municipal Market", 1.09),
        ("Margao", "Margao Wholesale Market", 1.07),
    ],
    "Jammu & Kashmir": [
        ("Srinagar", "Srinagar Parimpora Fruit Mandi", 1.05),
        ("Jammu", "Jammu Narwal Mandi", 1.02),
    ],
    "Tripura": [
        ("Agartala", "Agartala Battala Mandi", 1.02),
    ],
    "Meghalaya": [
        ("Shillong", "Shillong Iewduh Market", 1.04),
    ],
    "Manipur": [
        ("Imphal", "Imphal Khwairamband Market", 1.03),
    ],
    "Nagaland": [
        ("Dimapur", "Dimapur Wholesale Mandi", 1.02),
    ],
    "Mizoram": [
        ("Aizawl", "Aizawl Bara Bazar Market", 1.05),
    ],
}

# Comprehensive all-India crops list (per quintal in INR, representative modal price)
# (crop_name, category, variety, grade, base_modal_inr, msp_inr_or_none, spread_pct)
INDIA_COMMODITIES: list[tuple[str, str, str, str, float, Optional[float], float]] = [
    # Cereals
    ("Paddy (Rice)", "Cereals", "Sona Masoori / Common", "FAQ", 2380.0, 2300.0, 0.08),
    ("Basmati Rice", "Cereals", "Pusa 1121", "Fine", 4250.0, None, 0.10),
    ("Wheat", "Cereals", "Sharbati / Lokwan", "FAQ", 2520.0, 2425.0, 0.07),
    ("Maize (Corn)", "Cereals", "Yellow Hybrid", "FAQ", 2290.0, 2225.0, 0.09),
    ("Jowar (Sorghum)", "Cereals", "Maldandi / Hybrid", "FAQ", 3460.0, 3371.0, 0.08),
    ("Bajra (Pearl Millet)", "Cereals", "Hybrid", "FAQ", 2680.0, 2625.0, 0.07),
    ("Ragi (Finger Millet)", "Cereals", "Local Medium", "FAQ", 4350.0, 4290.0, 0.08),
    # Pulses
    ("Tur / Red Gram (Arhar)", "Pulses", "FAQ Whole", "FAQ", 7950.0, 7550.0, 0.10),
    ("Moong (Green Gram)", "Pulses", "Whole Green", "FAQ", 8850.0, 8682.0, 0.09),
    ("Urad (Black Gram)", "Pulses", "Whole Black", "FAQ", 7650.0, 7400.0, 0.10),
    ("Chana (Bengal Gram)", "Pulses", "Desi Bold", "FAQ", 6120.0, 5650.0, 0.08),
    ("Masoor (Lentil)", "Pulses", "Red Whole", "FAQ", 6820.0, 6700.0, 0.07),
    # Oilseeds
    ("Groundnut", "Oilseeds", "Bold / Pods", "FAQ", 6980.0, 6783.0, 0.09),
    ("Soybean", "Oilseeds", "Yellow", "FAQ", 4950.0, 4892.0, 0.08),
    ("Mustard", "Oilseeds", "Black / Yellow", "FAQ", 6080.0, 5950.0, 0.07),
    ("Sunflower", "Oilseeds", "Hybrid Seed", "FAQ", 7340.0, 7280.0, 0.08),
    ("Sesame (Til)", "Oilseeds", "White", "Fine", 9420.0, 9267.0, 0.11),
    ("Castor Seed", "Oilseeds", "Medium", "FAQ", 6240.0, None, 0.07),
    # Cash Crops
    ("Cotton", "Cash Crops", "Long Staple (Kapas)", "Medium", 7350.0, 7521.0, 0.09),
    ("Sugarcane", "Cash Crops", "Co-86032", "FAQ", 355.0, 340.0, 0.06),
    ("Jute", "Cash Crops", "TD-5 Raw", "Medium", 5480.0, 5335.0, 0.08),
    # Spices
    ("Chilli (Dry Red)", "Spices", "Guntur Teja", "Fine", 16800.0, None, 0.14),
    ("Turmeric", "Spices", "Finger / Bulb", "FAQ", 13600.0, None, 0.12),
    ("Coriander", "Spices", "Eagle / Badami", "FAQ", 7450.0, None, 0.10),
    ("Cumin (Jeera)", "Spices", "Bold Clean", "Fine", 24800.0, None, 0.11),
    ("Black Pepper", "Spices", "Garbled", "Fine", 64500.0, None, 0.08),
    ("Ginger (Fresh)", "Spices", "Local Washed", "Medium", 6200.0, None, 0.15),
    ("Garlic", "Spices", "Desi Medium", "Medium", 11200.0, None, 0.14),
    # Vegetables
    ("Tomato", "Vegetables", "Hybrid Local", "FAQ", 2400.0, None, 0.22),
    ("Onion", "Vegetables", "Red Nashik / Bellary", "Medium", 2850.0, None, 0.18),
    ("Potato", "Vegetables", "Jyoti / Kufri", "FAQ", 1950.0, None, 0.14),
    ("Brinjal (Eggplant)", "Vegetables", "Round / Purple", "FAQ", 2150.0, None, 0.18),
    ("Cabbage", "Vegetables", "Green", "FAQ", 1480.0, None, 0.17),
    ("Cauliflower", "Vegetables", "Local Medium", "FAQ", 2100.0, None, 0.18),
    ("Okra (Bhindi)", "Vegetables", "Tender Green", "FAQ", 3150.0, None, 0.16),
    ("Green Chilli", "Vegetables", "Local Pungent", "FAQ", 3850.0, None, 0.19),
    # Fruits
    ("Banana", "Fruits", "Robusta / Cavendish", "Medium", 2650.0, None, 0.14),
    ("Mango", "Fruits", "Banganapalli / Alphonso", "Fine", 5800.0, None, 0.20),
    ("Apple", "Fruits", "Himachal Royal", "Fine", 9200.0, None, 0.15),
    ("Grapes", "Fruits", "Thompson Seedless", "Fine", 6400.0, None, 0.16),
    ("Pomegranate", "Fruits", "Bhagwa", "Fine", 9800.0, None, 0.14),
    ("Orange", "Fruits", "Nagpur Mandarin", "Medium", 4400.0, None, 0.15),
    ("Papaya", "Fruits", "Taiwan Red Lady", "FAQ", 2200.0, None, 0.16),
]

CATEGORIES = ["All", "Cereals", "Pulses", "Oilseeds", "Cash Crops", "Spices", "Vegetables", "Fruits"]


def list_india_locations() -> dict:
    """Return sorted states and their districts for frontend selectors."""
    states = sorted(INDIA_STATES_MARKETS.keys())
    districts_by_state = {
        st: [
            {"district": d, "market_name": m}
            for d, m, _ in INDIA_STATES_MARKETS[st]
        ]
        for st in states
    }
    return {
        "states": states,
        "districts_by_state": districts_by_state,
        "categories": CATEGORIES,
    }


def resolve_state_district(state: str = "", district: str = "", user_state: str = "", user_district: str = "") -> tuple[str, str]:
    """Match requested or profile state/district to the closest known Indian state/district."""
    target_state = (state or "").strip()
    if not target_state and user_state:
        target_state = user_state.strip()

    matched_state = ""
    if target_state and target_state.lower() != "all india":
        for st in INDIA_STATES_MARKETS:
            if st.lower() == target_state.lower() or target_state.lower() in st.lower():
                matched_state = st
                break

    # If state wasn't matched, try inferring state from district
    target_district = (district or "").strip() or (user_district or "").strip()
    if not matched_state and target_district:
        td = target_district.lower()
        for st, entries in INDIA_STATES_MARKETS.items():
            for d, m, _ in entries:
                if d.lower() == td or td in d.lower() or td in m.lower():
                    return st, d

    if not matched_state:
        return ("All India" if target_state.lower() == "all india" else "Telangana"), ""

    matched_district = ""
    if target_district and target_district.lower() != "all":
        for d, m, _ in INDIA_STATES_MARKETS[matched_state]:
            if d.lower() == target_district.lower() or target_district.lower() in d.lower() or target_district.lower() in m.lower():
                matched_district = d
                break

    return matched_state, matched_district


def _stable_jitter(seed_text: str, low: float = -0.055, high: float = 0.055) -> float:
    digest = hashlib.sha256(seed_text.encode("utf-8")).digest()
    frac = int.from_bytes(digest[:2], "big") / 65535.0
    return low + (high - low) * frac


def infer_crop_category(commodity_name: str) -> str:
    low = (commodity_name or "").lower()
    for name, cat, *_ in INDIA_COMMODITIES:
        if name.lower() in low or low in name.lower():
            return cat
    if any(k in low for k in ["rice", "paddy", "wheat", "maize", "corn", "jowar", "bajra", "ragi", "barley"]):
        return "Cereals"
    if any(k in low for k in ["dal", "gram", "moong", "urad", "tur", "arhar", "chana", "masoor", "pea", "bean"]):
        return "Pulses"
    if any(k in low for k in ["groundnut", "soy", "mustard", "sesame", "sunflower", "castor", "linseed"]):
        return "Oilseeds"
    if any(k in low for k in ["cotton", "sugarcane", "jute", "tobacco"]):
        return "Cash Crops"
    if any(k in low for k in ["chilli", "turmeric", "cumin", "jeera", "coriander", "pepper", "cardamom", "ginger", "garlic"]):
        return "Spices"
    if any(k in low for k in ["tomato", "onion", "potato", "brinjal", "cabbage", "cauliflower", "okra", "bhindi", "carrot"]):
        return "Vegetables"
    if any(k in low for k in ["banana", "mango", "apple", "grape", "orange", "pomegranate", "papaya", "guava"]):
        return "Fruits"
    return "Other"


def lookup_msp(commodity_name: str) -> Optional[float]:
    low = (commodity_name or "").lower()
    for name, _cat, _var, _grd, _base, msp, _spread in INDIA_COMMODITIES:
        if msp and (name.lower() in low or low in name.lower()):
            return msp
    return None


def build_india_market_rows(
    state: str = "",
    district: str = "",
    category: str = "",
    search: str = "",
) -> list[dict]:
    """Generate comprehensive, state/district-differentiated Indian mandi market rows."""
    today_label = datetime.now().strftime("%d %b %Y")
    day_seed = datetime.now().strftime("%Y-%m-%d")

    is_all_india = (state or "").lower() == "all india"
    if is_all_india:
        # Pick representative major hub per state
        hubs = [
            (st, entries[0][0], entries[0][1], entries[0][2])
            for st, entries in INDIA_STATES_MARKETS.items()
        ]
    else:
        st_key = state if state in INDIA_STATES_MARKETS else "Telangana"
        entries = INDIA_STATES_MARKETS[st_key]
        if district:
            filtered = [e for e in entries if e[0].lower() == district.lower()]
            chosen = filtered if filtered else entries
        else:
            chosen = entries
        hubs = [(st_key, d, m, f) for d, m, f in chosen]

    rows: list[dict] = []
    idx = 1000
    cat_filter = (category or "").strip().lower()
    q = (search or "").strip().lower()

    for c_name, c_cat, variety, grade, base_modal, msp, spread_pct in INDIA_COMMODITIES:
        if cat_filter and cat_filter != "all" and c_cat.lower() != cat_filter:
            continue

        # For All India view, show 1 representative market per commodity to keep payload fast & clean
        if is_all_india:
            hub_pick = hubs[abs(hashlib.md5(c_name.encode()).digest()[0]) % len(hubs)]
            target_hubs = [hub_pick]
        elif district:
            target_hubs = hubs[:1]
        else:
            # Rotate top hub in state so user sees variety across districts
            pick = hubs[idx % len(hubs)]
            target_hubs = [pick]

        for st_name, dist_name, market_name, region_factor in target_hubs:
            if q and not (
                q in c_name.lower()
                or q in c_cat.lower()
                or q in dist_name.lower()
                or q in st_name.lower()
                or q in market_name.lower()
                or q in variety.lower()
            ):
                idx += 1
                continue

            delta = _stable_jitter(f"{day_seed}:{st_name}:{dist_name}:{c_name}")
            modal = round(base_modal * region_factor * (1.0 + delta) / 5.0) * 5.0
            if base_modal < 1000:
                modal = round(base_modal * region_factor * (1.0 + delta), 0)
            min_p = round(modal * (1.0 - spread_pct))
            max_p = round(modal * (1.0 + spread_pct * 0.92))

            chg_pct = round(_stable_jitter(f"chg:{day_seed}:{st_name}:{c_name}", -4.2, 5.4), 1)
            # Build 7-day trend series ending at modal
            trend = []
            for d_back in range(6, 0, -1):
                step_j = _stable_jitter(f"t:{day_seed}:{d_back}:{st_name}:{c_name}", -0.04, 0.04)
                trend.append(round(modal * (1.0 - (chg_pct / 100.0) * (d_back / 6.0) + step_j)))
            trend.append(round(modal))

            dist_km = 8 + (int.from_bytes(hashlib.md5(f"{dist_name}:{c_name}".encode()).digest()[:1], "big") % 65)

            rows.append({
                "id": idx,
                "crop_name": c_name,
                "category": c_cat,
                "variety": variety,
                "grade": grade,
                "state": st_name,
                "district": dist_name,
                "market_name": market_name,
                "distance_km": dist_km if not is_all_india else None,
                "min_price": min_p,
                "max_price": max_p,
                "price_per_quintal": modal,
                "msp": msp,
                "change_pct": chg_pct,
                "trend_series": trend,
                "arrival_date": today_label,
                "unit": "quintal",
            })
            idx += 1

    return rows
