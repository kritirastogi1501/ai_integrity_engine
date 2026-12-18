"""Synthetic dataset text. Each section is a list of (heading, paragraph) tuples.

Provenance: all texts were authored for this project (original human-style answers written by the
project author with AI assistance, plus one deliberately LLM-style answer). No real student data.
"""
CASE_PROMPT = (
    "Aurora Cycles is a mid-sized European bicycle manufacturer with annual revenue of 180 million euros, "
    "62 percent of which comes from premium road and gravel bikes. Management is considering a 40 million euro "
    "investment to enter the electric bicycle (e-bike) market over the next three years. Participants must "
    "(1) assess the attractiveness of the e-bike segment, (2) evaluate Aurora's capabilities relative to competitors, "
    "(3) recommend whether to build, partner or acquire, and (4) outline key risks and a phased implementation plan. "
    "Submissions must be no longer than three pages, must cite all external data sources, and must be original work. "
    "Plagiarism, including the unattributed use of AI-generated text, will result in disqualification. "
    "All figures in the case exhibits are in euros unless otherwise stated. Teams should state every assumption "
    "explicitly, justify their recommendation with quantitative evidence where possible, and clearly separate facts "
    "taken from the case from their own judgement."
)

ALPHA = [
    ("1. Market attractiveness", "The e-bike segment is attractive but unevenly so. European unit sales have grown roughly 20% a year since 2019, yet the growth is concentrated in city commuting and trekking models where Aurora has no brand presence. In Aurora's own gravel and road niche, motor-assisted models make up under 8% of sales. We therefore treat the segment as attractive in size, but only moderately attractive for Aurora's specific position."),
    ("2. Capabilities", "Aurora's capabilities are mixed. Its frame engineering and carbon-layup expertise are real strengths, and dealer loyalty in southern Germany and Austria is high. However, the firm has no in-house battery management or motor control software, and its dealers lack training to service electrical systems. Competitors such as Cube and Riese & Muller already own these skills, which will take Aurora at least two years to match."),
    ("3. Recommendation", "We recommend a partnership rather than building or acquiring. A joint development agreement with an established motor supplier would cap Aurora's upfront cost at about 14 million euros, leaving the remaining budget as a reserve. Acquisition would consume nearly the entire 40 million and import a company culture that Aurora's management has little experience integrating. Building alone is the slowest option."),
    ("4. Risks and plan", "Three risks stand out: battery supply shortages, dealer resistance, and warranty costs from unfamiliar electrical failures. We would mitigate these with dual sourcing for cells, a certification programme for dealer technicians, and a warranty reserve of two percent of e-bike revenue. The plan runs in three phases: a pilot with one gravel e-bike in year one, a three-model line in year two, and city models only if pilot margins exceed 12 percent in year three."),
]

BRAVO = [
    ("1. Market attractiveness", "Our analysis starts from the observation that e-bikes carry structurally higher gross margins than conventional bicycles, around 32 percent against 24 percent, because of the premium consumers accept for assisted riding. Demand is also less cyclical, since commuters substitute e-bikes for car trips when fuel prices rise. For these reasons we judge the segment strongly attractive, provided Aurora can reach scale quickly."),
    ("2. Supply chain exposure", "Operating margins contracted by 4.2 percent over the third quarter because supply chain disruption raised component costs faster than Aurora could adjust retail prices. This episode shows how exposed the company is to imported drive units and batteries. Any e-bike entry must therefore be paired with a sourcing strategy that reduces dependence on a single Asian supplier."),
    ("3. Capabilities", "Aurora's relative strength lies in its distribution network of 340 specialist dealers, which competitors selling online cannot easily replicate. Its weakness is working capital: inventory of batteries ties up cash and carries shelf-life risk. We estimate that every additional month of battery inventory costs roughly 1.1 million euros in carrying costs."),
    ("4. Recommendation and risks", "We recommend acquiring a small German drive-unit specialist for between 25 and 30 million euros. Owning the motor technology secures supply, protects margins and gives Aurora an asset competitors cannot copy. The main risks are overpaying and integration delays, which we would manage through an earn-out structure that ties 30 percent of the price to delivery milestones. We project break-even in year three and a return on invested capital of 11 percent by year five."),
]

CHARLIE = [
    ("1. The rider's point of view", "We looked at the case from the rider's point of view. Aurora's customers are enthusiasts aged 35 to 55 who value ride feel and weight above all else. Many tell reviewers that they would consider a motor only if it disappeared into the frame and added little weight. This suggests the opportunity is not mass-market commuter e-bikes but lightweight assisted performance bikes."),
    ("2. Niche and capabilities", "Lightweight assist is a small but fast-growing niche, with premium prices of 5,000 to 8,000 euros. Aurora's carbon expertise gives it a real head start here because rivals struggle to hide batteries inside slim tubes. Its weakness is brand awareness outside the enthusiast community, where it is virtually unknown to casual riders."),
    ("3. Recommendation", "Because the niche rewards design excellence more than motor technology, we favour buying standard drive components from a supplier and concentrating internal effort on frame integration. This build-and-source approach requires about 18 million euros, mostly for tooling and testing. It keeps Aurora's identity intact, which matters greatly to its loyal customers."),
    ("4. Risks", "The largest risk is that enthusiasts reject any motor as a betrayal of the brand. We would test this with a limited run of 500 bikes sold to existing customers, collecting feedback before scaling. A second risk is that larger competitors copy lightweight designs once the niche proves profitable, so patents on integrated battery tubes should be filed early."),
]

CHARLIE_PARAPHRASE = [
    ("1. The cyclist's perspective", "Our assessment adopts the perspective of the cyclist. Aurora's buyers are passionate riders between 35 and 55 who prize handling and low weight over everything else. A lot of them say in reviews that they would accept an electric motor only when it is concealed inside the frame and barely increases mass. That points to an opening in featherweight motor-assisted performance machines instead of mainstream commuter electric bicycles."),
    ("2. Niche and strengths", "Light-assist models form a modest yet quickly expanding niche, selling at top-end prices between 5,000 and 8,000 euros. Aurora's expertise in carbon fibre gives it a genuine lead, since competitors find it hard to conceal batteries within thin tubing. Where it falls short is name recognition beyond the enthusiast crowd; occasional riders hardly know the company."),
    ("3. Our proposal", "As this niche pays off for outstanding design rather than for motor engineering, we prefer to purchase off-the-shelf drive parts from a vendor and focus in-house resources on integrating them into the frame. Such a build-and-source route costs around 18 million euros, chiefly for tooling and testing, and it preserves Aurora's character, which its devoted clientele cares about enormously."),
    ("4. Dangers", "The biggest danger is that keen riders reject any motor as a betrayal of the marque. We would examine this through a small production run of 500 bikes offered to current customers, gathering their opinions prior to expanding. Another danger is that bigger rivals imitate the featherweight designs after the niche proves lucrative, so patents covering integrated battery tubes ought to be filed soon."),
]

DELTA = [
    ("1. Operations", "From an operations perspective the decisive question is whether Aurora's Portuguese assembly plant can handle a second product architecture. The plant currently runs at 78 percent utilisation building about 95,000 frames a year. E-bikes need battery handling, high-voltage testing and different quality gates, so we expect a conversion cost of roughly 6 million euros before any bike is sold."),
    ("2. Sustainability", "Sustainability is both an opportunity and a constraint. Regulators in the European Union are tightening battery recycling rules from 2027, which will force manufacturers to take back used packs. A firm that designs for repair from the start can turn this obligation into a service revenue stream, while latecomers will carry costs they did not plan for."),
    ("3. Recommendation", "We therefore recommend a staged build. In the first stage Aurora assembles a single model using a purchased motor and a third-party battery pack, keeping capital spending under 15 million euros. In the second stage, once volumes pass 8,000 units a year, the company should reconsider bringing battery pack assembly in house to capture margin and control quality."),
    ("4. Risks and metrics", "Key risks are plant downtime during conversion, lithium cell price swings and skill shortages in electrical testing. We would schedule conversion during the winter low season, sign twelve-month fixed-price cell contracts and fund apprenticeships with a local technical college. Success would be measured by first-pass quality above 97 percent and on-time delivery above 92 percent."),
]

HEAVY = [
    ("Market sizing", "Our team sized the opportunity bottom-up. Starting from 5.1 million e-bikes sold in Europe last year, we kept only the segments Aurora can credibly serve: premium trekking, gravel and road-assist. That leaves about 640,000 units, worth 2.9 billion euros at average selling prices of 4,500 euros. A realistic five percent share by year four would equal roughly 32,000 bikes."),
    ("Competition", "Competitive intensity is high but fragmented. No brand holds more than 9 percent of the premium assist segment, and several leaders are pure e-bike companies with limited road heritage. Aurora's heritage is therefore a differentiator, but only if marketing connects it to the new product convincingly."),
    ("Recommendation", "Our recommendation is to acquire a minority stake of 30 percent in a promising battery-integration start-up, paired with an exclusive supply agreement. This costs about 9 million euros, secures differentiated technology and avoids the integration burden of a full acquisition. If the start-up performs, Aurora holds an option to buy the remainder."),
    ("Risks", "Risks include dilution of the Aurora brand, dependence on a small partner and uncertain exit terms. We would negotiate board representation, step-in rights if the partner fails to deliver, and pre-agreed valuation formulas. A three-phase rollout, starting with two dealer regions in 2027, limits exposure while data accumulates."),
]
HEAVY_TABLE = [["Option", "Cost (EUR m)", "Time to market", "Risk"],
               ["Build alone", "35", "36 months", "High"],
               ["Partner", "14", "18 months", "Medium"],
               ["Acquire", "28", "24 months", "High"],
               ["Minority stake", "9", "20 months", "Medium"]]

AI_GENERATED = [
    ("Introduction", "Aurora Cycles stands at a pivotal juncture as it considers entering the rapidly evolving electric bicycle market. In today's dynamic landscape, a comprehensive strategic approach is paramount to ensure long-term success. This analysis delves into the market attractiveness, internal capabilities, strategic options, and risk considerations associated with the proposed investment."),
    ("Market Attractiveness", "The e-bike segment presents a multifaceted opportunity characterized by robust growth, increasing consumer awareness of sustainability, and supportive government incentives. Moreover, urbanization and the rising cost of traditional transportation are driving demand. Furthermore, technological advancements in battery efficiency are enhancing the overall value proposition for consumers. Therefore, the market can be considered highly attractive."),
    ("Competitive Capabilities", "Aurora possesses several key strengths, including a strong brand reputation, extensive engineering expertise, and a well-established dealer network. Additionally, the company has a loyal customer base that values quality and performance. However, Aurora must also address potential gaps in battery technology and software integration. By leveraging its existing strengths and investing in targeted capability development, Aurora can enhance its competitive positioning."),
    ("Strategic Recommendation", "Ultimately, a hybrid approach that combines strategic partnerships with selective in-house development is recommended. This approach allows Aurora to leverage external expertise while maintaining control over core competencies. Moreover, it enables the company to mitigate risk, optimize resource allocation, and accelerate time to market."),
    ("Risks and Implementation", "Key risks include supply chain disruptions, regulatory changes, and intense competition. To mitigate these risks, Aurora should implement a phased rollout, foster strong stakeholder relationships, and continuously monitor market trends. In conclusion, by adopting a holistic and data-driven approach, Aurora can successfully navigate the e-bike landscape and achieve sustainable growth."),
]

EXTERNAL_COPY = [
    ("Introduction", "This submission reviews whether Aurora Cycles should enter the e-bike market. Our analysis draws on theory about integration and on market evidence."),
    ("Integration theory", None),   # filled from reference_corpus/vertical_integration.txt (first 5 sentences)
    ("Market background", None),    # filled from reference_corpus/electric_bicycle_market.txt (first 4 sentences)
    ("Our view", "Based on these ideas, we believe Aurora should pursue limited vertical integration in battery assembly while buying motors from partners. A pilot programme in two countries would test demand before the full investment is committed. The main risk is that dealers may lack the skills to service batteries, so a training budget of one million euros is included."),
]

# ---- spoken scripts for the MP4 pitches -------------------------------------------------------
PITCH_READS_BRAVO = BRAVO[1][1]   # verbatim paragraph from the Bravo PDF (cross-modal copy)
PITCH_ORIGINAL = ("Hi everyone. Our pitch focuses on the dealer experience. We found that technicians at independent "
                  "bike shops spend nearly forty minutes diagnosing a single electrical fault today. We propose a "
                  "diagnostic tablet that cuts this to ten minutes, and a certification badge that dealers can "
                  "advertise to their customers.")
PITCH_READS_REFERENCE = ("Porter's five forces is a framework for analysing the competitive intensity of an industry. "
                         "It examines the threat of new entrants, the bargaining power of suppliers, the bargaining "
                         "power of buyers, the threat of substitute products and the rivalry among existing competitors.")
