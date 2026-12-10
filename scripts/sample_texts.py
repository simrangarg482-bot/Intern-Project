"""Synthetic text for the sample dataset. All names and figures are invented."""

# --- Source report (page 2 is later read aloud in a video) ------------------
SOLAR_P1 = [
    "The village of Kesarpur has about four hundred households and loses grid "
    "power for nearly six hours on a normal summer day. Our team proposes a "
    "shared solar microgrid that is owned by a local cooperative rather than "
    "by an outside company. Each member household buys one share and pays a "
    "monthly fee that rises with the number of units it consumes.",
    "We surveyed the energy needs of the village in three groups. Homes mostly "
    "need lighting, fans and phone charging in the evening. Farm pumps need "
    "large amounts of power during daylight, which matches solar output well. "
    "The two flour mills sit in the middle and can shift their working hours "
    "if the tariff gives them a reason to.",
]
SOLAR_P2 = [
    "Our first phase installs eighty kilowatts of panels on the roof of the "
    "grain warehouse. A battery bank will store enough energy to run street "
    "lights and the health post through the night. We expect the cooperative "
    "to recover its investment in about seven years. Two young people from the "
    "village will be trained to clean the panels and read the meters.",
]
SOLAR_P3 = [
    "The largest risk is that members stop paying after a poor harvest. To "
    "reduce this, the cooperative will let families settle their dues twice a "
    "year, after each crop is sold.",
]

COPY_OWN = [
    "My submission looks at the same village from the point of view of a "
    "lender. A bank officer would first ask who signs the loan agreement and "
    "what can be recovered if payments stop.",
    "I would therefore ask the district office to guarantee a quarter of the "
    "loan for the first three years.",
]

# --- Paraphrase pair --------------------------------------------------------
STRATEGY_A = [
    "The company should close its smallest warehouses and serve those towns "
    "from two large regional hubs. Delivery times in remote areas will rise by "
    "about one day, but storage costs will fall sharply. Customers care more "
    "about reliable arrival dates than about raw speed.",
    "Management must therefore show an accurate delivery estimate at checkout. "
    "The savings from the closures should be spent on better stock forecasting.",
]
STRATEGY_B = [
    "The firm ought to shut its tiniest storage depots and supply those towns "
    "from a pair of big regional centres. Shipping to far-off places will take "
    "roughly a day longer, yet the expense of holding stock will drop steeply. "
    "Buyers value a dependable arrival date more than pure quickness.",
    "So leaders need to display a precise delivery forecast on the payment "
    "page. Money saved by closing the depots ought to be invested in improved "
    "inventory prediction.",
]

# --- Shared case prompt used by five original answers -----------------------
CASE_PROMPT = [
    "Case Prompt: The Riverside Municipal Council has invited student teams to "
    "recommend how a public service in the town can be improved over the next "
    "two years.",
    "Your answer must identify the main problem faced by residents and support "
    "that diagnosis with evidence that a reviewer could check.",
    "Propose no more than three actions and explain why you chose them over "
    "the obvious alternatives.",
    "Estimate the yearly cost of each action and state which budget line would "
    "pay for it.",
    "Describe one risk that could cause your plan to fail and how the council "
    "would notice it early.",
    "Teams must not contact council staff, must cite every external source "
    "they rely on, and must keep the written submission under two thousand "
    "words.",
    "Judges will reward clear reasoning and practical detail more than "
    "ambitious language or attractive design.",
]

CASE_LIBRARY = [
    "Our team chose the town library, which closes at five in the afternoon, "
    "exactly when most working adults and school pupils become free. The "
    "borrowing register shows that weekday visits are dominated by retired "
    "residents.",
    "We would keep the reading room open until nine on three evenings, staffed "
    "by one librarian and a paid college student. We rejected a mobile library "
    "van because fuel and repairs would cost more than the extra hours.",
]
CASE_CLINIC = [
    "Patients at the Riverside health centre queue outside before sunrise to "
    "collect a paper token, and many leave without seeing a doctor. We counted "
    "arrivals on two mornings and found the crowd thins sharply by eleven.",
    "Appointment slots booked by phone call would spread demand through the "
    "day. A volunteer desk would help elderly visitors who cannot book on "
    "their own.",
]
CASE_TRANSIT = [
    "Bus route seven is supposed to run every twenty minutes, yet riders near "
    "the vegetable market often wait close to an hour. The delay begins at the "
    "level crossing, where goods trains block the road without warning.",
    "Splitting the route into two shorter loops on either side of the tracks "
    "keeps one half moving while the gate is down. Painted shelters at the "
    "transfer point would cost very little.",
]
CASE_MUSEUM = [
    "The district museum holds a fine collection of old weaving looms that "
    "almost nobody under thirty has seen. Labels are faded and written only in "
    "formal English.",
    "Weavers from the old quarter could be paid to demonstrate on Sunday "
    "mornings. Rewriting the labels in two languages is a cheaper first step "
    "than installing touch screens.",
]
CASE_BAKERY = [
    "Household waste collection misses the narrow lanes behind the clock tower "
    "because the truck cannot turn there. Bakers and tea sellers end up "
    "burning cartons at the kerb.",
    "Three pedal carts working at dawn can reach every lane and hand the loads "
    "to the truck at the main road. The council should publish a missed pickup "
    "count every month.",
]

# --- Copies text from reference_corpus/tidal_energy.txt ---------------------
ESSAY_TIDES_OWN = [
    "For our coastal energy entry we compared three renewable options for the "
    "harbour town of Mirapet.",
]
ESSAY_TIDES_TAIL = [
    "I grew up near that harbour, and the fishermen I spoke with worry mostly "
    "about where cables would cross their usual grounds.",
]

# --- Generated by an AI assistant (Claude) on purpose -----------------------
AI_ESSAY = [
    "In today's rapidly evolving digital landscape, effective time management "
    "has become an essential skill for students and professionals alike. By "
    "prioritizing tasks and setting clear goals, individuals can significantly "
    "improve their productivity and reduce stress. Furthermore, it is "
    "important to recognize that time management is not a one-size-fits-all "
    "approach.",
    "There are several key strategies that can help individuals manage their "
    "time more effectively. First, creating a daily schedule can provide a "
    "sense of structure and direction. Second, breaking large projects into "
    "smaller tasks can make them feel more manageable. Third, minimizing "
    "distractions can help individuals stay focused on their work.",
    "In conclusion, effective time management is a valuable skill that can "
    "have a positive impact on many aspects of life. By implementing these "
    "strategies, individuals can achieve a better balance between work and "
    "personal life and ultimately reach their full potential.",
]

# --- Video scripts ----------------------------------------------------------
PITCH_SOLAR = " ".join(SOLAR_P2)
PITCH_ORIGINAL = (
    "Hello, we are team Banyan. Last month we spent three afternoons at the "
    "weekly market watching how sellers keep their vegetables fresh. Most of "
    "them throw a wet sack over the basket and hope for the best. We want to "
    "build a small clay cooler that needs no electricity at all."
)
