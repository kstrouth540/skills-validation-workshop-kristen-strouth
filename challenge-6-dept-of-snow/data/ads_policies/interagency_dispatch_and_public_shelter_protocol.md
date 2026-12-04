# Alaska Department of Snow (ADS) Interagency Operations: Alaska State Troopers Coordination, Search & Rescue SLAs, and Public Warming Shelters

**Document ID:** ADS-IOP-2026-003  
**Effective Date:** October 1, 2026  
**Division:** Emergency Management, Interagency Dispatch, and Public Safety  
**Partner Agencies:** Alaska State Troopers (AST), Alaska Division of Homeland Security & Emergency Management (DHS&EM), American Red Cross of Alaska, Municipal Fire/Rescue  

---

## 1. Purpose and Authority
This protocol establishes interagency communication standards, command structures, life-safety Search and Rescue (SAR) Service Level Agreements (SLAs) for stranded motorists in severe winter conditions, and public warming shelter activation rules across the State of Alaska during catastrophic snow events.

---

## 2. Alaska State Troopers (AST) Coordination & Joint Command

During winter emergency conditions, operational unity between ADS maintenance crews and AST law enforcement is critical to preserve public safety and road integrity.

```
+-----------------------------------------------------------------------------------+
|                        ADS / AST UNIFIED DISPATCH WORKFLOW                        |
+-----------------------------------------------------------------------------------+
  [Incident Detected / 911]  --> Automated CAD Cross-Feed (ADS CAD <-> AST CAD)
                 |
  [Unified Command (ICS)]    --> Joint Incident Commander (ADS Chief + AST Commander)
                 |
  [ALMR Interoperability]    --> Dedicated Talkgroups: SOA-OPS-1 / ADS-AST-MUTUAL
                 |
  [Alaska 511 Syndication]  --> Road Closure Broadcast within 5 Minutes of Action
```

### 2.1 Incident Command System (ICS) Integration
- **Joint Operations Center (JOC) Activation:** Upon declaration of a **Tier 2 or Tier 3 Snow Emergency**, ADS and AST activate the JOC at regional headquarters (Anchorage, Fairbanks, and Palmer).
- **Command Structure:** The ADS Maintenance Superintendent and AST Detachment Commander co-chair the Unified Command. ADS retains operational control over snow clearance, physical barricades, and heavy equipment; AST retains authority over civilian vehicle interdiction, evacuations, and mandatory route closures.

### 2.2 Communications Interoperability
- **Alaska Land Mobile Radio (ALMR):** All ADS supervisor vehicles and dispatch consoles are keyed to statewide P25 ALMR talkgroups. Primary tactical channel is **`SOA-OPS-1`**; emergency pass operations utilize **`ADS-AST-MUTUAL`**.
- **Computer Aided Dispatch (CAD) Synchronization:** Distress calls logging trapped motorists or collisions automatically populate in both ADS CAD and AST CAD without manual phone dispatch transfer.
- **Alaska 511 System SLA:** Any highway closure, chain-up order, or opening must be updated on the public **Alaska 511** web, telephone, and API feed within **5.0 minutes** of physical field execution.

---

## 3. Stranded Motorist Rescue SLAs & Response Protocol

Extreme sub-zero cold combined with high-latitude storms creates rapid-onset hypothermia hazards. Winter vehicle rescues are treated as urgent life-safety incidents governed by strict response time SLAs.

### 3.1 Rescue Response Service Level Agreements (SLAs)

Clock time begins at the exact timestamp when a motorist's location is reported via 911 CAD, roadside emergency callbox, satellite inReach SOS, or patrol contact.

| Weather & Thermal Environment | Ambient Temperature / Wind Chill | Rescue Response SLA (On-Scene Arrival) | Mandatory Assets Dispatched |
|---|---|---|---|
| **Critical Severe Winter Environment** | **Ambient Temp $< 0^\circ\text{F}\;(-17.8^\circ\text{C})$** OR Active Blizzard / Whiteout Conditions | **$\le$ 30 Minutes** | ADS Heavy Lead Plow + AST Tactical Patrol 4x4 + Tracked Over-Snow SAR Vehicle (BV206/Sno-Cat) |
| **Moderate Winter Environment** | **Ambient Temp $\ge 0^\circ\text{F}\;(-17.8^\circ\text{C})$** and winds $< 30\text{ mph}$ | **$\le$ 60 Minutes** | ADS Patrol Truck + AST Unit or Contract Heavy Wrecker with Winter Escort |

### 3.2 Deployment of Tracked Over-Snow Rescue Assets
- When roadway impassability prevents standard four-wheel-drive patrol vehicles from advancing (snow drifts $> 24$ inches or avalanche debris), ADS immediately launches tracked all-terrain vehicles:
  - **Hägglunds BV206 Dual-Cab Carrier** or **Tucker Sno-Cat 2000**.
- **Standard Emergency Equipment Loadout on Rescue Trackers:**
  - Arctic trauma kit and hypothermia rewarming wraps (chemical thermal blankets, 8-hour oxygen heaters).
  - High-calorie emergency survival rations and vacuum-insulated hot fluid dispensers (5 gallons).
  - Dual satellite transceiver (Iridium Extreme / Garmin inReach) with real-time GPS telemetry back to JOC.
  - Emergency 12V vehicle battery booster packs and tow chains rated at 35,000 lbs.

---

## 4. Public Warming Shelter Activation Protocols

Public warming centers and congregate emergency shelters provide temporary life-support refuges during power outages, extreme cold freezes, or widespread multi-vehicle pass stranding.

### 4.1 Activation Thresholds & Triggers
A regional Public Warming Shelter must be formally activated within **2 hours** of any of the following triggers being validated:
1. **Prolonged Power Disruption:** Electrical grid outage affecting $\ge 150$ residential households lasting longer than **2.0 hours** when ambient temperatures are **$\le 0^\circ\text{F}\;(-17.8^\circ\text{C})$**.
2. **Highway Travel Blockade:** Stranded motorist count exceeds **25 individuals** stranded along any closed highway corridor (e.g., Turnagain Pass, Thompson Pass, Broad Pass) unable to be immediately extracted to permanent lodging.
3. **Civil Emergency Declaration:** Local borough mayor or Governor declares a **Tier 3 Snow Emergency** mandating community refuge for vulnerable populations and unhoused individuals.

### 4.2 Designated Facility Categories & Tier Hierarchy
- **Tier 1 Primary Regional Shelters:** Municipal Civic Centers and High School Gymnasium complexes (equipped with commercial cafeteria kitchens and whole-facility backup power).
- **Tier 2 Secondary Community Shelters:** Regional middle schools, municipal community centers, and local fire stations.
- **Tier 3 Tactical Pass Shelters:** Department maintenance stations and Alaska National Guard armories located directly along remote highway corridors (e.g., Silvertip Station at MP 63 Seward Hwy, Ernestine Camp at MP 62 Richardson Hwy).

### 4.3 Mandatory Facility Standards & Resource Provisions
Each active warming shelter must provide:
- **Auxiliary Generation:** Automatic emergency diesel generator capacity with a minimum certified **72-hour fuel supply** maintained on-site.
- **Thermal Capacity:** HVAC heating systems capable of maintaining minimum indoor temperatures of **$68^\circ\text{F}\;(20.0^\circ\text{C})$** regardless of sub-zero exterior temperatures.
- **Bedding & Nutrition:** One standard emergency fold-out cot and two wool/thermal blankets per registered evacuee, administered in partnership with the American Red Cross of Alaska. Minimum 3-day stock of Ready-to-Eat meals (MREs) and potable water (3 gallons per person per day).
- **ADS Snow Route Clearance Priority:** ADS plow routes servicing designated active shelters are immediately upgraded to **Priority 1 status**, guaranteeing continuous access for emergency medical services (EMS), supply tankers, and evacuee buses.
