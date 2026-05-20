import json
import os

base_dir = os.path.dirname(os.path.abspath(__file__))
data_path = os.path.join(base_dir, "data", "bangalore_localities.json")

with open(data_path, "r") as f:
    localities = json.load(f)

# Master plans data mapping
master_plans = {
    "Whitefield": "BMRDA Comprehensive Development Plan (CDP) 2031 focuses on expanding the EPIP zone. KIADB has acquired additional 500 acres near Hoskote for IT/Hardware parks. BWSSB Cauvery Stage V pipeline is extending water supply coverage here. BMRCL Purple Line is fully operational.",
    "Koramangala": "BDA Revised Master Plan (RMP) 2031 designates this strictly as a mixed-use residential zone. No new large-scale commercial land conversions are sanctioned by BBMP. BWSSB upgrading legacy drainage networks.",
    "Indiranagar": "Under BBMP Smart City initiative. Strict BDA zoning laws restrict commercial high-rises on residential cross roads, though 100ft road remains a commercial spine. BWSSB actively replacing old water lines.",
    "HSR Layout": "BDA RMP 2031 maintains strict residential zoning for interior sectors. No KIADB industrial sanctions; purely driven by BDA urban planning. BBMP overseeing intensive localized water management.",
    "Hebbal": "Massive BDA infrastructure sanctions for the Hebbal junction overhaul. BMRCL Phase 2B sanctioned. Identified as a core transit-oriented development (TOD) zone directly feeding into KIA.",
    "Devanahalli": "Massive KIADB land banks: 3000 acres sanctioned for Aerospace Park, ITIR (Information Technology Investment Region), and Science Park. BMRDA master plan heavily focuses on aerotropolis growth surrounding KIA.",
    "Electronic City": "Governed by ELCITA (Electronic City Industrial Township Authority). KIADB Phase 3 expansions and zoning for deep-tech hardware manufacturing. BMRCL Yellow Line sanctioned.",
    "Bellandur": "BBMP and BDA are implementing strict NGT (National Green Tribunal) buffer zones around Bellandur lake. BWSSB is mandating and upgrading STP capacities. Future commercial sanctions are heavily regulated.",
    "Malleswaram": "Heritage zone under BDA RMP 2031. Strict Floor Area Ratio (FAR) regulations by BBMP to prevent hyper-densification. BWSSB water networks are well-established.",
    "Yelahanka": "BDA master plan identifies it as a high-density residential and educational hub. Sanctions for new flyovers connecting to KIA and DODDABALLAPUR road. BMRCL expansion towards Airport.",
    "MG Road": "CBD zoning regulations apply. Very high FAR for existing commercial, but new land acquisition is virtually impossible under current BDA plans. BMRCL underground interchange.",
    "Sarjapur Road": "BDA RMP 2031 designates massive land parcels for residential development. STRR (Satellite Town Ring Road) alignment sanctioned by NHAI. BWSSB expanding Cauvery Stage V to resolve water scarcity.",
    "Hennur Road": "Part of the BDA comprehensive development plan for North Bangalore. Identified for residential layouts with controlled commercial strips, driven by KIA proximity.",
    "Rajajinagar": "Older BDA layout. Sanctions primarily revolve around redevelopment of old industrial lands (like the Binny Mills area) into high-rise residential under BBMP purview. BMRCL Green Line operational.",
    "Yeshwanthpur": "Designated as a transit hub in BDA RMP. APMC yard expansion and Suburban rail nodes are officially sanctioned. BMRCL Green Line and upcoming K-RIDE alignments.",
    "Vijayanagar": "Standard BDA residential zoning. No major KIADB or IT sanctions. Focus is on BBMP civic amenities and BMRCL Purple Line feeder roads.",
    "Jayanagar": "Protected residential zoning under BDA. Strict regulations against commercializing interior blocks to preserve neighborhood character. Robust legacy BWSSB infrastructure.",
    "JP Nagar": "BDA mixed-use zoning. Later phases (8th, 9th) have higher FAR sanctions for high-rise residential projects with new BWSSB pipeline integration.",
    "Bannerghatta Road": "BMRCL Pink Line alignment dictates TOD (Transit-Oriented Development) zoning, allowing higher FAR along the metro corridor under BDA regulations.",
    "Marathahalli": "BDA and BBMP focus on decongestion plans. Commercial zoning is saturated; new sanctions are strictly vetted for traffic impact. BWSSB expanding coverage via Cauvery Phase V.",
    "KR Puram": "Identified as a major multi-modal transit hub. Sanctions for K-RIDE suburban rail and BMRCL Blue Line interchange.",
    "UB City": "CBD special commercial zone. Governed by high-density, high-value commercial sanctions under BDA. Full BBMP and BWSSB premium civic support.",
    "Vasanth Nagar": "Cantonment proximity means strict height restrictions and military NOC requirements for new developments. BDA residential regulations apply.",
    "Richmond Town": "Central zone with heritage preservation guidelines. New BBMP sanctions are rare and highly regulated.",
    "Jakkur": "BDA RMP 2031 categorizes the lake vicinity under strict environmental buffer zones. Residential sanctions require stringent NGT and BBMP compliance.",
    "Thanisandra": "Massive residential zoning sanctioned under the BDA CDP to support the Manyata Tech Park ecosystem. Excellent connectivity routes towards KIA."
}

for loc in localities:
    name = loc["locality"]
    loc["government master plans and KIADB/BDA sanctions"] = master_plans.get(name, "Standard BDA RMP 2031 zoning applies.")

with open(data_path, "w") as f:
    json.dump(localities, f, indent=4)

print("Data updated successfully.")
