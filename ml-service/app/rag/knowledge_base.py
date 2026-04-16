"""
KrishiSahayak - Agricultural Knowledge Base for RAG Pipeline
Curated documents for retrieval-augmented generation covering
Maharashtra agriculture, government schemes, crop management, and soil health.
"""

AGRICULTURAL_DOCUMENTS = [
    # ── Government Schemes ──────────────────────────────────────
    {
        "id": "scheme_pmkisan",
        "title": "PM-KISAN Scheme",
        "content": """PM-KISAN (Pradhan Mantri Kisan Samman Nidhi) provides Rs 6,000 per year to farmer families in three equal installments of Rs 2,000. Eligibility: All landholding farmer families with cultivable land. Apply through local CSC center or pmkisan.gov.in. Documents needed: Aadhaar card, bank account, land records. Maharashtra farmers can also apply through MahaDBT portal.""",
        "category": "government_scheme",
        "language": "en"
    },
    {
        "id": "scheme_pmfby",
        "title": "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
        "content": """PMFBY provides crop insurance at low premium rates: 2% for Kharif crops, 1.5% for Rabi crops, and 5% for commercial/horticultural crops. Coverage includes drought, flood, hailstorm, cyclone, pest attack, and disease. Claims are settled based on Crop Cutting Experiments (CCE). Apply before sowing season deadline through bank or CSC. In Maharashtra, major claims have been for soybean and cotton due to erratic rainfall.""",
        "category": "government_scheme",
        "language": "en"
    },
    {
        "id": "scheme_mahadbt",
        "title": "Maharashtra Government Agriculture Schemes via MahaDBT",
        "content": """MahaDBT portal (mahadbt.maharashtra.gov.in) offers multiple agriculture subsidies: (1) Farm Mechanization - up to 50% subsidy on tractors, implements; (2) Drip/Sprinkler Irrigation - up to 55% subsidy under PMKSY; (3) Greenhouse/Polyhouse - up to 50% subsidy; (4) National Horticulture Mission - subsidies for fruit orchards; (5) Birsa Munda Krishi Kranti Yojana for tribal farmers. Apply online with 7/12 extract, Aadhaar, and bank details.""",
        "category": "government_scheme",
        "language": "en"
    },
    # ── Crop Management ─────────────────────────────────────────
    {
        "id": "crop_cotton_management",
        "title": "Cotton Crop Management in Maharashtra",
        "content": """Cotton (Kapus) is Maharashtra's primary cash crop grown in Vidarbha and Marathwada. Varieties: BT Cotton (Bollgard II) is most common. Sowing: May-June with 90x60 cm spacing. Fertilizer: 100:50:50 NPK kg/ha, apply 50% N at sowing, rest at 30-45 days. Pest management: Pink bollworm - use pheromone traps, spray at ETL; Sucking pests (jassids, whitefly) - neem oil spray early. Picking: Start 150-160 days after sowing when bolls open 50%. Average yield: 15-20 quintals/ha with good management.""",
        "category": "crop_management",
        "language": "en"
    },
    {
        "id": "crop_soybean_management",
        "title": "Soybean Cultivation Guide for Maharashtra",
        "content": """Soybean is Maharashtra's most important Kharif crop, grown on 40 lakh hectares. Varieties: JS-335, MAUS-71, MAUS-158, KDS-726. Sowing: June 15-30, seed rate 75 kg/ha, row spacing 30-45 cm. Seed treatment: Thiram 3g/kg + Rhizobium culture. Fertilizer: 30:60:30 NPK kg/ha at sowing. Weed management: Pendimethalin pre-emergence + one hand weeding at 30 days. Diseases: Rust - spray Hexaconazole; YMV - use resistant varieties. Harvest: When 95% pods turn brown. MSP 2024-25: Rs 4,892/quintal.""",
        "category": "crop_management",
        "language": "en"
    },
    {
        "id": "crop_sugarcane_management",
        "title": "Sugarcane Production in Western Maharashtra",
        "content": """Sugarcane is a major crop in Western Maharashtra (Kolhapur, Sangli, Pune, Satara). Varieties: CoM-0265, CoVSI-9805, Co-86032. Planting: Adsali (July-Aug) gives highest yield; Suru (Oct-Nov); Pre-seasonal (Dec-Jan). Seed rate: 40,000-45,000 setts/ha. Fertilizer: 250:115:115 NPK kg/ha in splits. Drip irrigation saves 40% water - highly recommended. Trash mulching improves soil moisture. Average yield: 80-100 tonnes/ha (Adsali), 60-80 tonnes/ha (Suru). Maharashtra produces 85 MT sugarcane annually.""",
        "category": "crop_management",
        "language": "en"
    },
    {
        "id": "crop_onion_nashik",
        "title": "Onion Cultivation in Nashik Region",
        "content": """Nashik produces 30% of India's onions. Three seasons: Kharif (June-July planting), Late Kharif (Sept-Oct), Rabi (Dec-Jan). Rabi crop stores best. Varieties: N-2-4-1, Baswant-780, Agrifound Light Red. Nursery: 45-day seedlings, transplant at 15x10 cm spacing. Fertilizer: 100:50:50 NPK kg/ha + 20kg Sulphur. Diseases: Purple blotch - spray Mancozeb; Thrips - Fipronil spray. Stop irrigation 10-15 days before harvest. Proper curing and storage reduce post-harvest losses from 30% to 10%.""",
        "category": "crop_management",
        "language": "en"
    },
    # ── Soil Health ─────────────────────────────────────────────
    {
        "id": "soil_health_card",
        "title": "Soil Health Card and Soil Testing",
        "content": """Soil Health Card (SHC) scheme provides farmers with information on soil nutrient status and fertilizer recommendations. Get soil tested at district soil testing labs or KVK (Krishi Vigyan Kendra). Collect soil samples at 15-20 cm depth from 10-15 spots in a zigzag pattern. Best time: after harvest, before sowing. Key parameters: pH (ideal 6.0-7.5), N (>280 kg/ha high), P (>25 kg/ha high), K (>280 kg/ha high), Organic Carbon (>0.75% good). Based on results, apply only required fertilizers - this saves 20-30% cost.""",
        "category": "soil_health",
        "language": "en"
    },
    {
        "id": "soil_improvement",
        "title": "Improving Soil Health Naturally",
        "content": """Methods to improve soil health in Maharashtra: (1) Green manuring with Dhaincha or Sunhemp - adds 20-25 kg N/ha; (2) Vermicompost - apply 2-3 tonnes/ha; (3) Crop rotation - legume + cereal rotation fixes nitrogen; (4) Zero tillage reduces soil compaction; (5) Mulching with crop residue conserves moisture; (6) Biofertilizers (Rhizobium, PSB, Azotobacter) reduce chemical fertilizer need by 25%; (7) Lime application for acidic soils (pH<5.5) - apply 2-4 quintals/ha. Vidarbha soils are typically black cotton soil (vertisol) with high clay content.""",
        "category": "soil_health",
        "language": "en"
    },
    # ── Water Management ────────────────────────────────────────
    {
        "id": "water_drip_irrigation",
        "title": "Drip Irrigation for Maharashtra Farmers",
        "content": """Drip irrigation saves 40-60% water compared to flood irrigation. Government subsidy: up to 55% under PMKSY (Pradhan Mantri Krishi Sinchayee Yojana) through MahaDBT. Ideal for: sugarcane, grapes, pomegranate, vegetables, cotton. Components: main line, sub-main, laterals, drippers. Dripper spacing: 30-60 cm depending on crop. Fertigation (fertilizer through drip) increases nutrient use efficiency by 30%. Annual maintenance: flush lines monthly, clean filters weekly. ROI: recovered in 2-3 seasons through water/fertilizer savings and yield increase.""",
        "category": "water_management",
        "language": "en"
    },
    {
        "id": "water_watershed",
        "title": "Watershed Management and Rainwater Harvesting",
        "content": """Jalyukta Shivar Abhiyan - Maharashtra's watershed program for drought-proofing villages. Farm pond: minimum 30x30x3 meters, lined with HDPE sheet. Government provides subsidy up to Rs 75,000 for farm ponds. Contour bunding reduces soil erosion and increases groundwater recharge. Check dams across nallahs store 50,000-2 lakh liters water. Compartment bunding effective for black soil areas. These measures can increase well water level by 2-3 meters.""",
        "category": "water_management",
        "language": "en"
    },
    # ── Market Information ──────────────────────────────────────
    {
        "id": "market_msp",
        "title": "Minimum Support Price (MSP) 2024-25",
        "content": """MSP for major crops in Maharashtra (2024-25 Kharif): Paddy Rs 2,300/q, Jowar Rs 3,371/q, Bajra Rs 2,625/q, Maize Rs 2,225/q, Tur Rs 7,550/q, Moong Rs 8,682/q, Urad Rs 7,400/q, Cotton (Medium) Rs 7,121/q, Cotton (Long) Rs 7,521/q, Soybean Rs 4,892/q, Sunflower Rs 7,280/q. Rabi 2024-25: Wheat Rs 2,425/q, Gram Rs 5,650/q, Safflower Rs 5,940/q. Sell at APMC yards or through e-NAM portal for transparent pricing.""",
        "category": "market",
        "language": "en"
    },
    {
        "id": "market_enam",
        "title": "e-NAM Electronic Market Platform",
        "content": """e-NAM (National Agriculture Market) is an online trading platform for agricultural commodities. Farmers can check real-time mandi prices across India at enam.gov.in. Benefits: transparent price discovery, reduced middlemen, direct payment to bank account. In Maharashtra, 118 APMC mandis are linked to e-NAM. Register with Aadhaar and bank details at your local APMC. Commodities traded: cereals, pulses, oilseeds, spices, fruits, vegetables. Commission: varies by APMC, typically 1-2%.""",
        "category": "market",
        "language": "en"
    },
    # ── Pest Management ─────────────────────────────────────────
    {
        "id": "pest_ipm",
        "title": "Integrated Pest Management (IPM) for Maharashtra",
        "content": """IPM approach reduces pesticide use by 50%: (1) Cultural control - crop rotation, trap crops, timely sowing; (2) Biological control - Trichogramma cards for bollworm (5-6 cards/ha), NPV spray, ladybird beetles for aphids; (3) Mechanical control - pheromone traps (5/ha), light traps, hand picking; (4) Chemical control ONLY at ETL (Economic Threshold Level). Common ETLs: Cotton bollworm - 5% damaged squares; Soybean leaf miner - 30% damaged leaves; Gram pod borer - 2 larvae/plant. Always use recommended dose, maintain spray diary.""",
        "category": "pest_management",
        "language": "en"
    },
    {
        "id": "pest_fall_armyworm",
        "title": "Fall Armyworm Management in Maize and Jowar",
        "content": """Fall Armyworm (Spodoptera frugiperda) is a serious pest of maize and jowar in Maharashtra. Identification: green-brown caterpillars with inverted Y on head, window-pane feeding on leaves, whorl damage. Management: (1) Apply sand + lime in whorl; (2) Spray 5% NSKE (Neem Seed Kernel Extract); (3) Release Telenomus remus parasitoid; (4) At ETL spray Emamectin benzoate 5SG @ 0.4g/L or Spinetoram 11.7SC @ 0.5ml/L. Avoid broad-spectrum pesticides as they kill natural enemies. Scout fields weekly from seedling to tasseling stage.""",
        "category": "pest_management",
        "language": "en"
    },
    # ── Hindi documents ─────────────────────────────────────────
    {
        "id": "hindi_soil_testing",
        "title": "मिट्टी परीक्षण कैसे करें",
        "content": """मिट्टी की जांच हर 2-3 साल में करवानी चाहिए। नमूना लेने का तरीका: खेत में 10-15 जगहों से 15-20 सेमी गहराई से मिट्टी लें, अच्छी तरह मिलाकर 500 ग्राम का नमूना बनाएं। जांच के लिए जिला मृदा परीक्षण प्रयोगशाला या KVK में जमा करें। रिपोर्ट में N, P, K, pH और जैविक कार्बन की जानकारी मिलेगी। इसके आधार पर खाद की मात्रा तय करें - इससे 20-30% खाद की बचत होती है।""",
        "category": "soil_health",
        "language": "hi"
    },
    {
        "id": "hindi_pmkisan",
        "title": "पीएम-किसान योजना जानकारी",
        "content": """पीएम-किसान योजना में सभी किसान परिवारों को सालाना 6,000 रुपये तीन किस्तों में मिलते हैं (2,000 रुपये प्रत्येक)। आवेदन: pmkisan.gov.in या नजदीकी CSC सेंटर पर। जरूरी दस्तावेज: आधार कार्ड, बैंक खाता, खतौनी/7-12 उतारा। महाराष्ट्र के किसान MahaDBT पोर्टल से भी आवेदन कर सकते हैं।""",
        "category": "government_scheme",
        "language": "hi"
    },
    # ── Marathi documents ───────────────────────────────────────
    {
        "id": "marathi_kapus",
        "title": "कापूस पिकाचे व्यवस्थापन",
        "content": """कापूस हे महाराष्ट्रातील प्रमुख नगदी पीक आहे. विदर्भ आणि मराठवाड्यात मोठ्या प्रमाणावर घेतले जाते. वाण: BT कापूस (बोलगार्ड II). पेरणी: मे-जून, अंतर 90x60 सेमी. खत: 100:50:50 NPK किलो/हेक्टर. गुलाबी बोंड अळी: फेरोमोन सापळे लावा (5/हेक्टर), ETL वर फवारणी करा. रस शोषक किडी: निम तेल 5ml/लिटर फवारणी. वेचणी: 150-160 दिवसांनी बोंडे 50% उघडल्यावर.""",
        "category": "crop_management",
        "language": "mr"
    },
    {
        "id": "marathi_soil",
        "title": "जमीन आरोग्य सुधारणा",
        "content": """जमिनीचे आरोग्य सुधारण्यासाठी उपाय: (1) हिरवळीचे खत - ताग किंवा धैंचा पेरा, 25 किलो नत्र/हेक्टर मिळते; (2) गांडूळ खत - 2-3 टन/हेक्टर वापरा; (3) पीक फेरपालट - कडधान्य + तृणधान्य; (4) आच्छादन (मल्चिंग) - ओलावा टिकवते; (5) जैविक खते (रायझोबियम, PSB) - रासायनिक खतांची 25% बचत. विदर्भातील काळी कापूस माती (वर्टिसोल) मध्ये चिकणमातीचे प्रमाण जास्त असते.""",
        "category": "soil_health",
        "language": "mr"
    },
]
