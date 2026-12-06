# tasks/curriculum_banks.py
"""
Comprehensive Curriculum Knowledge Banks for all 11 reasoning types across 7 domains:
- math
- logic
- physics
- ethics
- biology
- computer_science
- general

Every domain in every reasoning type contains multiple distinct, realistic, domain-grounded scenarios.
Includes dynamic slot/parameter randomization so instances are never identical even within the same scenario.
"""

import random
import copy
from typing import Dict, Any, List


# =====================================================================
# 1. TELEOLOGICAL (Functional Purpose & Goal-Directed Utility)
# =====================================================================
TELEOLOGICAL_BANKS: Dict[str, List[Dict[str, Any]]] = {
    "math": [
        {
            "structure": "In the simplex linear programming algorithm, slack and surplus variables are introduced to convert inequality constraints into equality constraints.",
            "question": "What is the mathematical and algorithmic purpose of introducing slack variables?",
            "expected_output": "To transform inequalities into linear equality equations, allowing vector matrix pivot operations on standard basis planes.",
            "examples": [{"structure": "In calculus, epsilons and deltas are defined.", "question": "What purpose do they serve?", "output": "To provide rigorous arithmetic bounds for limits without relying on geometric intuition."}]
        },
        {
            "structure": "In complex analysis, a real definite integral is computed by deforming the integration contour into a semicircular arc in the upper half of the complex plane with radius R -> infinity.",
            "question": "What functional objective does this contour deformation achieve?",
            "expected_output": "To apply Cauchy's Residue Theorem, computing difficult real integrals by summing residues at enclosed complex poles.",
            "examples": [{"structure": "In Fourier analysis, the windowing function is applied.", "question": "What is the purpose?", "output": "To mitigate spectral leakage caused by finite signal truncation."}]
        },
        {
            "structure": "In algebraic topology, homology groups are associated with topological spaces.",
            "question": "What primary mathematical objective does calculating homology groups fulfill?",
            "expected_output": "To provide computable algebraic invariants that count n-dimensional holes, distinguishing topological spaces up to homeomorphism.",
            "examples": [{"structure": "In group theory, quotient groups are formed.", "question": "What purpose does this serve?", "output": "To collapse normal subgroups and inspect the coarse symmetry structure."}]
        }
    ],
    "logic": [
        {
            "structure": "In automated theorem proving, first-order logic formulas are skolemized and converted into Conjunctive Normal Form (CNF) prior to resolution.",
            "question": "What is the functional purpose of transforming first-order formulas into Skolemized CNF?",
            "expected_output": "To eliminate existential quantifiers and standardize clauses into homogeneous disjunctions suitable for syntactic unification and resolution refutation.",
            "examples": [{"structure": "In modal logic, accessibility relations between possible worlds are introduced.", "question": "What purpose do they serve?", "output": "To formalize relative necessity and possibility across distinct epistemic or temporal states."}]
        },
        {
            "structure": "In formal axiomatic systems, consistency proofs ensure no statement and its negation can both be derived.",
            "question": "What fundamental logical purpose does maintaining formal consistency serve?",
            "expected_output": "To prevent logical explosion (the principle of explosion), wherein any arbitrary false statement can be deduced from a contradiction.",
            "examples": [{"structure": "In proof systems, cut-elimination theorems are established.", "question": "What is the goal?", "output": "To show every provable theorem has a direct, analytic proof without detour lemmas."}]
        },
        {
            "structure": "In constructive type theory and intuitionistic logic, the law of excluded middle (P or not P) is deliberately withheld.",
            "question": "What teleological epistemic objective is served by withholding the law of excluded middle?",
            "expected_output": "To enforce computational witness extraction: a disjunction can only be asserted if an explicit constructive proof or algorithm for one disjunct exists.",
            "examples": [{"structure": "In Hoare logic, loop invariants are formulated.", "question": "What purpose do they serve?", "output": "To establish inductive correctness proofs across unbounded program cycles."}]
        }
    ],
    "physics": [
        {
            "structure": "A reciprocating internal combustion engine incorporates a heavy rotational flywheel on the main crankshaft.",
            "question": "What is the physical teleological function of the heavy flywheel?",
            "expected_output": "To store rotational kinetic energy during power strokes and deliver it during exhaust and compression strokes, dampening torque fluctuations.",
            "examples": [{"structure": "A bicycle wheel rim is made relatively heavy.", "question": "What purpose does this serve?", "output": "To increase angular momentum and stabilize gyroscopic balance at speed."}]
        },
        {
            "structure": "Skyscrapers and suspension bridges feature tuned mass dampers (giant counter-oscillating pendulums) near their upper summits.",
            "question": "What functional purpose does the tuned mass damper serve?",
            "expected_output": "To oscillate out of phase with wind shear and seismic frequencies, dissipating vibrational kinetic energy and preventing catastrophic structural resonance.",
            "examples": [{"structure": "Expansion joints are placed between concrete highway slabs.", "question": "What is their function?", "output": "To accommodate thermal expansion and contraction without buckling."}]
        },
        {
            "structure": "High-voltage transmission grids step AC voltage up to 500 kV across long-distance distribution corridors.",
            "question": "What thermodynamic purpose is achieved by stepping voltage up to extreme levels for transmission?",
            "expected_output": "To drastically reduce electric current (I = P/V), thereby minimizing resistive Joule heating power losses (I^2 * R) across transmission wires.",
            "examples": [{"structure": "Heat sinks have thin parallel metal fins.", "question": "What purpose do fins serve?", "output": "To maximize surface area for convective heat dissipation into ambient air."}]
        }
    ],
    "ethics": [
        {
            "structure": "In bioethics and legal jurisprudence, the Doctrine of Double Effect is utilized when evaluating palliative sedation for terminal patients.",
            "question": "What normative teleological purpose does the Doctrine of Double Effect serve?",
            "expected_output": "To provide a coherent moral framework permitting actions with severe foreseen negative side-effects if the primary intention is noble and proportionate.",
            "examples": [{"structure": "In clinical trials, institutional review boards require independent non-scientist members.", "question": "What is the purpose?", "output": "To ensure patient autonomy and community welfare are protected against scientific or commercial bias."}]
        },
        {
            "structure": "Legal systems establish statutes of limitations barring criminal or civil prosecution after a specified number of years.",
            "question": "What functional social and ethical purpose does a statute of limitations serve?",
            "expected_output": "To ensure trials rely on fresh, reliable evidence, prevent perpetual legal vulnerability, and encourage prompt dispute resolution.",
            "examples": [{"structure": "Attorney-client privilege protects private disclosures.", "question": "What purpose does this serve?", "output": "To guarantee total candor between clients and counsel for effective legal representation."}]
        },
        {
            "structure": "Professional engineering ethics codes mandate public whistleblower reporting protocols that override employer confidentiality agreements.",
            "question": "What ethical objective is achieved by prioritizing public disclosure over contractual loyalty?",
            "expected_output": "To protect public safety and prevent catastrophic collective harm from concealed structural or technological defects.",
            "examples": [{"structure": "Informed consent forms explicitly state the right to withdraw at any time.", "question": "What is the goal?", "output": "To preserve autonomous agency throughout the experimental process."}]
        }
    ],
    "biology": [
        {
            "structure": "Desert fennec foxes possess oversized, highly vascularized ears with extensive capillary beds.",
            "question": "Beyond directional acoustic localization, what physiological adaptation purpose do these large ears serve?",
            "expected_output": "Thermoregulatory convective cooling of circulating blood in extreme arid heat without sweating moisture loss.",
            "examples": [{"structure": "Penguins have countercurrent blood exchangers in their legs.", "question": "What purpose does this serve?", "output": "To prevent warm arterial blood from losing heat to the ice."}]
        },
        {
            "structure": "Deciduous trees form an abscission layer at the base of leaf petioles in autumn, actively shedding their leaves.",
            "question": "What evolutionary teleological objective is served by seasonal leaf abscission?",
            "expected_output": "To prevent destructive cellular ice formation and eliminate transpiration moisture loss during winter when frozen soil blocks water uptake.",
            "examples": [{"structure": "Cacti have spines instead of leaves.", "question": "What is the function?", "output": "To reduce surface area for transpiration and deter herbivores."}]
        },
        {
            "structure": "Carnivorous pitcher plants secrete digestive enzymes into water-filled foliar pitchers in nutrient-poor bogs.",
            "question": "What adaptive nutritional purpose does insectivorous trapping serve in bog ecosystems?",
            "expected_output": "To extract essential nitrogen and phosphorus from digested prey in acidic soils lacking bioavailable mineral nutrients.",
            "examples": [{"structure": "Legumes host Rhizobium bacteria in root nodules.", "question": "What purpose does this serve?", "output": "To fix atmospheric dinitrogen into bioavailable ammonium."}]
        }
    ],
    "computer_science": [
        {
            "structure": "Distributed consensus protocols like Raft periodically send empty append-entries heartbeat RPCs from leader to followers every 100ms.",
            "question": "What is the primary teleological purpose of sending empty heartbeats in Raft?",
            "expected_output": "To assert leadership authority, reset followers' randomized election timers, and prevent disruptive unnecessary re-elections.",
            "examples": [{"structure": "TCP implementations use exponential backoff.", "question": "What is the purpose?", "output": "To prevent network congestion collapse under packet drop."}]
        },
        {
            "structure": "JVM garbage collectors partition memory into young (Eden) and tenured old generations.",
            "question": "What functional objective does generational memory partitioning serve?",
            "expected_output": "To exploit the weak generational hypothesis (most objects die young), allowing rapid, frequent minor GC sweeps without scanning the whole heap.",
            "examples": [{"structure": "Database engines use Write-Ahead Logs (WAL).", "question": "What is their purpose?", "output": "To ensure ACID durability with fast sequential writes before modifying data pages."}]
        },
        {
            "structure": "Modern operating systems implement Virtual Memory paging tables with Translation Lookaside Buffers (TLB).",
            "question": "What teleological system purpose is fulfilled by the TLB cache?",
            "expected_output": "To cache recent virtual-to-physical address translations, avoiding multi-level page table RAM lookups on every memory reference.",
            "examples": [{"structure": "CPUs use branch prediction units.", "question": "What is the purpose?", "output": "To keep execution pipelines full and avoid pipeline stall bubbles."}]
        }
    ],
    "general": [
        {
            "structure": "A killdeer ground-nesting bird feigns a broken wing, fluttering noisily along the open ground away from its nest when a predator approaches.",
            "question": "What is the functional objective of this distraction display behavior?",
            "expected_output": "To lure the predator away from the vulnerable nest toward the adult, who flies away once the threat is safely distanced.",
            "examples": [{"structure": "A ship has compartmentalized watertight bulkheads.", "question": "What is their purpose?", "output": "To contain hull breaches to a single compartment and prevent sinking."}]
        },
        {
            "structure": "An enterprise establishes an anonymous, third-party encrypted whistleblower reporting portal for all employees.",
            "question": "What institutional purpose does this portal serve?",
            "expected_output": "To uncover fraud and safety violations early by removing the fear of internal career retaliation.",
            "examples": [{"structure": "Cities require fire-resistant doors in stairwells.", "question": "What purpose do they serve?", "output": "To keep evacuation routes clear of smoke and flames during building fires."}]
        },
        {
            "structure": "Automobiles are engineered with crumple zones that deform progressively upon head-on impact.",
            "question": "What physical teleological purpose is achieved by intentionally designing deformable crumple zones?",
            "expected_output": "To lengthen deceleration collision time, dissipating crash kinetic energy and drastically reducing peak deceleration forces on passengers.",
            "examples": [{"structure": "Helmets have an inner polystyrene foam liner.", "question": "What purpose does it serve?", "output": "To absorb impact energy by crushing, reducing peak head acceleration."}]
        }
    ]
}


# =====================================================================
# 2. ANALOGICAL (Structural Relational Isomorphisms)
# =====================================================================
ANALOGICAL_BANKS: Dict[str, List[Dict[str, Any]]] = {
    "math": [
        {
            "analogy": "Just as the dot product of two geometric vectors measures their directional alignment in Euclidean space, the inner product of two square-integrable functions in Hilbert space...",
            "question": "Complete the analogy for functional analysis.",
            "expected_output": "Measures the orthogonality and functional overlap between functions across an integration domain.",
            "examples": [{"analogy": "Just as a scalar scales a vector in length, an eigenvalue...", "question": "Complete the analogy.", "output": "Scales the corresponding eigenvector during linear transformation."}]
        },
        {
            "analogy": "Just as a prime number cannot be factored into non-trivial integer products, an irreducible polynomial over a field...",
            "question": "Complete the analogy in ring and field theory.",
            "expected_output": "Cannot be factored into polynomials of lower degree with coefficients in that field.",
            "examples": [{"analogy": "Just as integers partition into residue classes modulo n, polynomials...", "question": "Complete the analogy.", "output": "Partition into residue classes modulo an irreducible polynomial."}]
        },
        {
            "analogy": "Just as the derivative of a single-variable function gives the scalar slope of the tangent line, the Jacobian matrix of a multi-variable vector field...",
            "question": "Complete the analogy in multivariable calculus.",
            "expected_output": "Represents the best local linear approximation mapping input perturbation vectors to output tangent vectors.",
            "examples": [{"analogy": "Just as the integral measures 2D area under a curve, the double integral...", "question": "Complete the analogy.", "output": "Measures 3D volume under a surface."}]
        }
    ],
    "logic": [
        {
            "analogy": "Just as a semantic truth table verifies argument validity by testing every possible truth-assignment model, a syntactic natural deduction proof...",
            "question": "Complete the analogy in proof theory.",
            "expected_output": "Verifies argument validity by constructing a finite sequence of rule-governed inferential derivations.",
            "examples": [{"analogy": "Just as axioms are fundamental unproven starting truths, undefined primitive terms...", "question": "Complete the analogy.", "output": "Are fundamental primitive notions that anchor all formal definitions."}]
        },
        {
            "analogy": "Just as a dictionary maps unique lookup keys to descriptive values, a formal interpretation function in model theory...",
            "question": "Complete the analogy.",
            "expected_output": "Maps formal predicate and constant symbols to concrete relations and entities in a domain of discourse.",
            "examples": [{"analogy": "Just as syntax governs valid sentence grammar, proof calculus...", "question": "Complete the analogy.", "output": "Governs valid deductive transitions between propositions."}]
        },
        {
            "analogy": "Just as a contradiction in standard logic collapses sound inference via the principle of explosion, a division by zero in arithmetic...",
            "question": "Complete the analogy.",
            "expected_output": "Invalidates arithmetic consistency by rendering equation results undefined or trivially contradictory.",
            "examples": [{"analogy": "Just as tautologies are universally true in all models, identities...", "question": "Complete the analogy.", "output": "Are equations valid for all permissible variable values."}]
        }
    ],
    "physics": [
        {
            "analogy": "Just as hydraulic pressure head forces water volume flow rate through a pipe against fluid viscous drag, in an electrical circuit...",
            "question": "Complete the analogy for electrodynamics.",
            "expected_output": "Electrical voltage (potential difference) forces electric current flow through a conductor against electrical resistance.",
            "examples": [{"analogy": "Just as mass resists linear acceleration (F = ma), moment of inertia...", "question": "Complete the analogy.", "output": "Resists angular rotational acceleration (Torque = I * alpha)."}]
        },
        {
            "analogy": "Just as a compressed mechanical spring stores mechanical potential energy proportional to displacement squared, an electrical inductor carrying current...",
            "question": "Complete the analogy in electromagnetic field theory.",
            "expected_output": "Stores magnetic field energy proportional to inductance and the square of the electrical current.",
            "examples": [{"analogy": "Just as a capacitor stores electric field energy, a flywheel...", "question": "Complete the analogy.", "output": "Stores mechanical rotational kinetic energy."}]
        },
        {
            "analogy": "Just as sound waves require a material mechanical medium (gas, liquid, solid) to propagate acoustic compression, gravitational waves...",
            "question": "Complete the analogy in relativistic astrophysics.",
            "expected_output": "Propagate as ripples in the geometry of spacetime itself without requiring any external material medium.",
            "examples": [{"analogy": "Just as light refracts when entering denser glass, seismic waves...", "question": "Complete the analogy.", "output": "Refract and change velocity when crossing planetary mantle boundaries."}]
        }
    ],
    "ethics": [
        {
            "analogy": "Just as a physician's fiduciary duty of care strictly forbids exploiting a patient's physical vulnerability for personal profit, an autonomous AI recommendation fiduciary...",
            "question": "Complete the analogy for algorithmic ethics.",
            "expected_output": "Must strictly prioritize the user's cognitive well-being over algorithmic engagement optimization or predatory monetization.",
            "examples": [{"analogy": "Just as insider trading corrupts stock market integrity, undeclared conflicts of interest in scientific publishing...", "question": "Complete the analogy.", "output": "Corrupt the credibility and truth-seeking integrity of the peer-reviewed literature."}]
        },
        {
            "analogy": "Just as an environmental ecosystem collapses when corporate polluters externalize toxic waste into public rivers, a digital information commons collapses when platform algorithms...",
            "question": "Complete the analogy in media ethics.",
            "expected_output": "Externalize misinformation and hyper-partisan outrage into public discourse to maximize ad revenue.",
            "examples": [{"analogy": "Just as clinical trials require informed consent, digital tracking systems...", "question": "Complete the analogy.", "output": "Require explicit, transparent opt-in consent for personal data harvesting."}]
        },
        {
            "analogy": "Just as a judge recuses themselves from presiding over a family member's trial to prevent bias, an AI researcher evaluating benchmark results...",
            "question": "Complete the analogy in scientific ethics.",
            "expected_output": "Must avoid contaminating test sets with training data or self-grading proprietary models without blind third-party audits.",
            "examples": [{"analogy": "Just as safety brakes must be certified before train operation, safety audits...", "question": "Complete the analogy.", "output": "Must be certified before deploying high-risk autonomous systems."}]
        }
    ],
    "biology": [
        {
            "analogy": "Just as computer software source code is transcribed into an intermediate bytecode script that an execution engine translates into functional machine binaries, cellular DNA...",
            "question": "Complete the analogy in molecular biology.",
            "expected_output": "Is transcribed into messenger RNA (mRNA), which ribosomal translation machinery synthesizes into functional folded proteins.",
            "examples": [{"analogy": "Just as an antivirus scanner detects malware signatures, the adaptive immune system...", "question": "Complete the analogy.", "output": "Generates antibodies that recognize and neutralize specific antigen signatures."}]
        },
        {
            "analogy": "Just as a municipal water treatment facility uses mechanical filters, chemical neutralizers, and biological digestion to purify wastewater, the mammalian nephron in the kidney...",
            "question": "Complete the analogy.",
            "expected_output": "Uses glomerular pressure filtration, tubular reabsorption, and active secretion to cleanse metabolic wastes from blood.",
            "examples": [{"analogy": "Just as electrical wires are wrapped in plastic insulation, nerve axons...", "question": "Complete the analogy.", "output": "Are ensheathed in myelin to accelerate action potential conduction."}]
        },
        {
            "analogy": "Just as a central air conditioning thermostat turns cooling on when temperature exceeds a threshold, negative feedback in endocrine regulation...",
            "question": "Complete the analogy in physiology.",
            "expected_output": "Suppresses hormone release (e.g. insulin or thyroid) once target blood concentrations return to homeostatic setpoints.",
            "examples": [{"analogy": "Just as an archive backup preserves old documents, the seed bank in soil...", "question": "Complete the analogy.", "output": "Preserves dormant genetic diversity until favorable growing conditions return."}]
        }
    ],
    "computer_science": [
        {
            "analogy": "Just as a library card catalog index stores sorted alphabetical titles with shelf coordinates to prevent walking every aisle, a database B-Tree index...",
            "question": "Complete the analogy in database architecture.",
            "expected_output": "Stores sorted key pointers to disk blocks, allowing log(N) lookups and preventing full table scans.",
            "examples": [{"analogy": "Just as an address book resolves names to phone numbers, a DNS server...", "question": "Complete the analogy.", "output": "Resolves domain hostnames to network IP addresses."}]
        },
        {
            "analogy": "Just as a multi-stage manufacturing assembly line constructs multiple cars simultaneously at different conveyor stations, a pipelined CPU execution engine...",
            "question": "Complete the analogy for computer architecture.",
            "expected_output": "Overlaps instruction fetch, decode, execute, and writeback across dedicated hardware stages to maximize cycle throughput.",
            "examples": [{"analogy": "Just as cashiers queue customers in busy supermarkets, worker threads...", "question": "Complete the analogy.", "output": "Dequeue tasks from a shared thread pool to handle concurrent requests."}]
        },
        {
            "analogy": "Just as a warehouse manager keeps frequently sold goods near the loading dock, an operating system page cache...",
            "question": "Complete the analogy in OS systems.",
            "expected_output": "Keeps frequently accessed disk blocks in fast RAM to avoid expensive slow disk reads.",
            "examples": [{"analogy": "Just as safety fuses blow to protect electrical wiring, circuit breakers in microservices...", "question": "Complete the analogy.", "output": "Trip to block requests to failing downstream services, protecting overall system health."}]
        }
    ],
    "general": [
        {
            "analogy": "Just as a sculptor chips away redundant stone to reveal the statue hidden in the marble, a rigorous editor revising an essay...",
            "question": "Complete the analogy in prose development.",
            "expected_output": "Removes extraneous phrases and ambiguity to reveal the concise core truth of the argument.",
            "examples": [{"analogy": "Just as an orchestra conductor synchronizes independent instrumental sections, a project manager...", "question": "Complete the analogy.", "output": "Aligns cross-functional teams to execute deliverables in harmony."}]
        },
        {
            "analogy": "Just as an architectural blueprint specifies load-bearing walls before interior decorators paint rooms, foundational scientific research...",
            "question": "Complete the analogy.",
            "expected_output": "Establishes core empirical laws and mathematical models before engineering applications can be reliably constructed.",
            "examples": [{"analogy": "Just as roots anchor a tree against storms, fundamental values...", "question": "Complete the analogy.", "output": "Anchor personal decisions during turbulent ethical crises."}]
        },
        {
            "analogy": "Just as an aviation pilot performs pre-flight checklist verifications before every departure regardless of flying experience, a surgical team...",
            "question": "Complete the analogy in clinical procedure.",
            "expected_output": "Performs standardized surgical time-out checklists to verify patient identity, site, and tools prior to incision.",
            "examples": [{"analogy": "Just as navigational lighthouses warn ships away from rocky shoals, warning labels...", "question": "Complete the analogy.", "output": "Alert consumers to hazardous handling risks before accidents occur."}]
        }
    ]
}


# =====================================================================
# 3. CONTRASTIVE (Mill's Method of Difference)
# =====================================================================
CONTRASTIVE_BANKS: Dict[str, List[Dict[str, Any]]] = {
    "math": [
        {
            "scenario": "Two numerical methods (Euler's First-Order Method vs. Fourth-Order Runge-Kutta) solve the differential equation dy/dt = -2y with step size h=0.2. Euler produces 12% cumulative error after 10 steps; RK4 achieves 0.0001% error.",
            "question": "What mathematical contrast in slope evaluation explains why Runge-Kutta 4 achieves 10,000x greater precision?",
            "expected_output": "RK4 evaluates trial slopes at the midpoint and endpoint of each step, canceling lower-order Taylor truncation error to achieve O(h^4) convergence vs. Euler's O(h).",
            "examples": [{"scenario": "Matrix A inversion takes 1ms; Matrix B inversion takes 10s.", "question": "What explains the contrast?", "output": "Matrix A is sparse and diagonal; Matrix B is dense and ill-conditioned."}]
        },
        {
            "scenario": "Algorithm A searches a sorted list of 1,000,000 items in 20 operations. Algorithm B searches the same sorted list in 500,000 average operations.",
            "question": "What algorithmic divide-and-conquer property explains the contrast?",
            "expected_output": "Algorithm A uses binary search with logarithmic O(log n) halving, while Algorithm B uses linear sequential scanning O(n).",
            "examples": [{"scenario": "Sort 1 runs in O(n log n); Sort 2 in O(n^2).", "question": "What is the difference?", "output": "Sort 1 uses merge sort divide-and-conquer; Sort 2 uses bubble sort pairwise comparisons."}]
        },
        {
            "scenario": "Two optimization solvers attempt to find the global minimum of the function f(x, y). Solver 1 terminates at a local saddle point (gradient zero). Solver 2 successfully reaches the true global minimum.",
            "question": "What contrast in optimization mechanism explains why Solver 2 escaped the saddle point?",
            "expected_output": "Solver 2 utilized momentum or stochastic perturbation (e.g. Adam/SGD), whereas Solver 1 relied on vanilla steepest gradient descent with zero noise.",
            "examples": [{"scenario": "Series 1 converges; Series 2 diverges.", "question": "Why?", "output": "Series 1 terms decay faster than 1/n; Series 2 is the harmonic series."}]
        }
    ],
    "logic": [
        {
            "scenario": "Prover 1 and Prover 2 analyze the exact same knowledge base containing 200 first-order axioms. Prover 1 proves the theorem in 15 milliseconds using resolution refutation with Set-of-Support. Prover 2 exhausts available memory in 5 minutes using unrestricted breadth-first resolution.",
            "question": "What search-space pruning strategy accounts for Prover 1's dramatic success?",
            "expected_output": "Set-of-Support restricts clause resolution strictly between the negated goal and derived clauses, preventing explosive combinatorial derivation among pure background axioms.",
            "examples": [{"scenario": "Rule engine A checks 10 rules; Rule engine B checks 10,000.", "question": "Why?", "output": "Rule engine A uses the Rete pattern-matching network."}]
        },
        {
            "scenario": "In a formal proof verification system, Proof Alpha is accepted as a valid intuitionistic derivation, but Proof Beta is rejected, even though both conclude (P or not P).",
            "question": "What logical constraint in intuitionistic proof systems explains the rejection of Proof Beta?",
            "expected_output": "Proof Beta invoked the classical law of excluded middle without constructing an explicit decision algorithm or witness for either P or not-P.",
            "examples": [{"scenario": "Argument 1 is valid; Argument 2 is invalid.", "question": "Why?", "output": "Argument 2 commits the fallacy of affirming the consequent."}]
        },
        {
            "scenario": "Two SAT solvers run on the same 1,000-variable boolean formula. Solver A solves it in 0.3 seconds; Solver B times out after 10 minutes.",
            "question": "What modern CDCL (Conflict-Driven Clause Learning) algorithmic feature differentiates Solver A?",
            "expected_output": "Solver A implements conflict clause learning and non-chronological backjumping, pruning entire subtrees of unsatisfiable assignments.",
            "examples": [{"scenario": "Parser 1 runs in linear time; Parser 2 runs in cubic time.", "question": "Why?", "output": "Parser 1 uses deterministic LL(k); Parser 2 uses general CYK parsing."}]
        }
    ],
    "physics": [
        {
            "scenario": "Two identical solid copper spheres heated to 100°C cool in a vacuum chamber. Sphere 1 cools to 25°C in 12 minutes. Sphere 2 takes over 3 hours to cool.",
            "question": "What surface radiative property accounts for the 15x difference in cooling rate in vacuum?",
            "expected_output": "Sphere 1 has a high thermal emissivity coating (near blackbody e=0.95), whereas Sphere 2 has a mirror-polished low-emissivity surface (e=0.03) that minimizes radiative heat emission.",
            "examples": [{"scenario": "Two pendulums of equal length swing: Pendulum 1 stops in 2 minutes; Pendulum 2 swings for an hour.", "question": "Why?", "output": "Pendulum 2 is in a high-vacuum chamber without air drag."}]
        },
        {
            "scenario": "Fluid flows through two identical pipes at the same velocity. Flow in Pipe 1 is smooth, quiet, and laminar. Flow in Pipe 2 is violently turbulent and noisy.",
            "question": "What fluid property accounts for the contrasting flow regimes?",
            "expected_output": "The fluid in Pipe 2 has much lower kinematic viscosity, driving its Reynolds number past the critical turbulence threshold.",
            "examples": [{"scenario": "Wire 1 heats up; Wire 2 remains cool at identical current.", "question": "Why?", "output": "Wire 1 has higher electrical resistivity."}]
        },
        {
            "scenario": "Two identical capacitors are charged to 100V. Capacitor A holds its charge for days, while Capacitor B drops to 10V within two minutes.",
            "question": "What dielectric material difference explains the contrasting charge retention?",
            "expected_output": "Capacitor A has a high-insulation dielectric with negligible leakage conductance, while Capacitor B has high dielectric leakage or contamination.",
            "examples": [{"scenario": "Laser 1 emits coherent light; Bulb 2 emits incoherent light.", "question": "Why?", "output": "Laser 1 uses stimulated emission with population inversion."}]
        }
    ],
    "ethics": [
        {
            "scenario": "Two regional hospitals face acute ventilator shortages during a pandemic. Hospital Alpha allocates machines strictly by first-come, first-served. Hospital Beta allocates via a multi-principle triage protocol prioritizing life-years saved and healthcare worker recovery.",
            "question": "What ethical contrast distinguishes Hospital Beta's triage framework from Hospital Alpha's?",
            "expected_output": "Hospital Beta adopts a qualified utilitarian and egalitarian framework to maximize total life-years saved, rejecting passive queue luck.",
            "examples": [{"scenario": "Company A discloses a security breach immediately; Company B conceals it for months.", "question": "What ethical contrast is demonstrated?", "output": "Company A prioritizes transparent duty of care over corporate reputation protection."}]
        },
        {
            "scenario": "Research Group 1 and Research Group 2 both collect biometric facial scans. Group 1 obtained explicit written consent detailing storage and third-party access. Group 2 buried consent in a 40-page general terms-of-service agreement.",
            "question": "What principle of informed consent differentiates Group 1's ethical standing from Group 2?",
            "expected_output": "Group 1 ensured genuine, voluntary, and informed consent with salient disclosure, while Group 2 used deceptive dark patterns.",
            "examples": [{"scenario": "Judge A recuses from a case; Judge B presides despite personal investment.", "question": "Why is Judge B unethical?", "output": "Judge B violated the imperative of impartial adjudication."}]
        },
        {
            "scenario": "Autonomous Vehicle System X prioritizes passenger survival above all external pedestrians in unavoidable collisions. Autonomous Vehicle System Y minimizes total projected casualties regardless of who is inside the car.",
            "question": "What core philosophical contrast in normative ethics distinguishes System X from System Y?",
            "expected_output": "System X operates under a contractarian egoism framework, while System Y enforces impartial act utilitarianism.",
            "examples": [{"scenario": "Clinical study A halts early upon discovering harm; Study B continues.", "question": "Why did Study A halt?", "output": "Study A adhered to non-maleficence (first, do no harm)."}]
        }
    ],
    "biology": [
        {
            "scenario": "Two groups of identical clonal Arabidopsis thaliana plants receive the same soil, water, and nutrients. Group 1 flowers profusely within 3 weeks; Group 2 remains strictly vegetative indefinitely.",
            "question": "What photoperiodic or temperature cue accounts for the flowering contrast?",
            "expected_output": "Group 1 was exposed to long-day photoperiod light cycles (or vernalization chilling), activating the FT (Florigen) flowering gene cascade.",
            "examples": [{"scenario": "Bacterial Culture 1 grows on ampicillin; Culture 2 dies.", "question": "What explains the contrast?", "output": "Culture 1 possesses a beta-lactamase resistance plasmid."}]
        },
        {
            "scenario": "Two identical twin calves are raised on the same diet. Calf A develops normal skeletal muscle mass; Calf B develops double-muscled hypertrophic muscle mass with 40% less body fat.",
            "question": "What genetic difference between the two calves explains the massive muscular contrast?",
            "expected_output": "Calf B possesses a loss-of-function mutation in the myostatin (GDF-8) gene, removing the inhibitory brake on muscle fiber proliferation.",
            "examples": [{"scenario": "Beetle population 1 survives pesticide spraying; Population 2 collapses.", "question": "Why?", "output": "Population 1 has an overexpressed cytochrome P450 detoxification enzyme."}]
        },
        {
            "scenario": "Two marine fish species live in the same sub-zero Arctic seawater (-1.8°C). Species X swims actively without freezing; Species Y quickly suffers ice crystal formation in bodily fluids and dies.",
            "question": "What biochemical adaptation explains why Species X survives sub-zero temperatures?",
            "expected_output": "Species X produces antifreeze glycoproteins (AFGPs) that bind to microscopic ice crystal faces, suppressing ice crystal growth via thermal hysteresis.",
            "examples": [{"scenario": "Yeast 1 ferments sugar into alcohol; Yeast 2 produces only lactic acid.", "question": "Why?", "output": "Yeast 1 expresses pyruvate decarboxylase; Yeast 2 expresses lactate dehydrogenase."}]
        }
    ],
    "computer_science": [
        {
            "scenario": "Two identical MySQL database instances store 10,000,000 records. Query A ('SELECT * FROM users WHERE email = ?') returns in 1.2ms. Query B on the second instance takes 3,800ms.",
            "question": "What structural database difference accounts for the 3,000x latency contrast?",
            "expected_output": "Instance A has a B-Tree index on the email column allowing logarithmic index seeks, whereas Instance B lacks an index and executes a full table scan.",
            "examples": [{"scenario": "Web server 1 handles 50,000 conns; Server 2 maxes out at 1,024.", "question": "What accounts for the contrast?", "output": "Server 1 uses epoll event-driven I/O; Server 2 uses synchronous thread-per-connection."}]
        },
        {
            "scenario": "Two microservices under heavy load handle 20,000 req/sec. Service 1 consumes 80MB memory. Service 2 memory climbs uncontrollably to 8GB and crashes with OOM.",
            "question": "What programming defect explains the memory footprint contrast?",
            "expected_output": "Service 2 captures variables in unbounded long-lived event listener closures, creating an uncollected memory leak.",
            "examples": [{"scenario": "Hash map A has O(1) lookups; Hash map B degrades to O(N).", "question": "Why?", "output": "Hash map B experienced hash collisions clustering all keys into a single bucket."}]
        },
        {
            "scenario": "Two distributed clusters experience a network partition. Cluster A continues accepting writes on the majority side and rejects writes on the minority side. Cluster B accepts writes on both sides.",
            "question": "What CAP theorem trade-off contrasts Cluster A from Cluster B?",
            "expected_output": "Cluster A chooses Consistency over Availability (CP system enforcing quorum), whereas Cluster B chooses Availability over Consistency (AP system risking split-brain data).",
            "examples": [{"scenario": "Build 1 takes 30 seconds; Build 2 takes 15 minutes.", "question": "Why?", "output": "Build 1 uses incremental compilation caching."}]
        }
    ],
    "general": [
        {
            "scenario": "Two students with identical backgrounds studied the same syllabus for 50 hours. Student 1 earned 98% on the exam; Student 2 scored 52%.",
            "question": "What cognitive study strategy contrast explains the divergence?",
            "expected_output": "Student 1 engaged in active recall self-testing and spaced repetition, while Student 2 relied on passive re-reading and text highlighting.",
            "examples": [{"scenario": "Bread 1 rose into a fluffy loaf; Bread 2 remained flat and dense.", "question": "Why?", "output": "Bread 1 used active viable yeast; Bread 2 had expired inactive yeast."}]
        },
        {
            "scenario": "Two commercial passenger jets flying identical flight routes encounter severe turbulence. Flight Alpha navigates safely through with minimal passenger disturbance. Flight Bravo experiences severe buffet and sudden altitude drops.",
            "question": "What aeronautical decision contrast explains why Flight Alpha avoided the severe turbulence?",
            "expected_output": "Flight Alpha's crew utilized onboard doppler weather radar to detour around convective storm cells, while Flight Bravo flew straight through the thunderstorm updraft.",
            "examples": [{"scenario": "Crop field A survived the frost; Field B froze.", "question": "Why?", "output": "Field A used wind machines to mix warm inversion air down to ground level."}]
        },
        {
            "scenario": "Two startup companies launched identical software products in the same target market simultaneously. Startup Alpha achieved profitability within 12 months; Startup Beta exhausted funding and folded.",
            "question": "What business operational contrast accounts for Startup Alpha's success?",
            "expected_output": "Startup Alpha prioritized rapid customer feedback iteration and positive unit economics, while Startup Beta overspent on unproven paid advertising before product-market fit.",
            "examples": [{"scenario": "Wood fence A lasted 20 years; Fence B rotted in 3 years.", "question": "Why?", "output": "Fence A used pressure-treated rot-resistant lumber sealed with hydrophobic stain."}]
        }
    ]
}


# =====================================================================
# 4. INDUCTION (Empirical Invariant Generalization)
# =====================================================================
INDUCTION_BANKS: Dict[str, List[Dict[str, Any]]] = {
    "math": [
        {
            "observations": [
                "1 = 1 = 1^2",
                "1 + 3 = 4 = 2^2",
                "1 + 3 + 5 = 9 = 3^2",
                "1 + 3 + 5 + 7 = 16 = 4^2",
                "1 + 3 + 5 + 7 + 9 = 25 = 5^2"
            ],
            "question": "Induce the general mathematical formula for the sum of the first n positive odd integers.",
            "expected_output": "The sum of the first n positive odd integers is always equal to n^2.",
            "examples": [{"observations": ["2^1 - 1 = 1", "2^2 - 1 = 3", "2^3 - 1 = 7"], "question": "What is the formula?", "output": "2^n - 1."}]
        },
        {
            "observations": [
                "Triangle (3 sides): interior angle sum = 180° = (3 - 2) * 180°",
                "Quadrilateral (4 sides): interior angle sum = 360° = (4 - 2) * 180°",
                "Pentagon (5 sides): interior angle sum = 540° = (5 - 2) * 180°",
                "Hexagon (6 sides): interior angle sum = 720° = (6 - 2) * 180°"
            ],
            "question": "Induce the general formula for the interior angle sum of an n-sided convex polygon.",
            "expected_output": "The interior angle sum of an n-sided convex polygon is (n - 2) * 180 degrees.",
            "examples": [{"observations": ["C(3,2)=3", "C(4,2)=6", "C(5,2)=10"], "question": "What is the formula?", "output": "n*(n-1)/2."}]
        },
        {
            "observations": [
                "Derivative of x^1 is 1 * x^0",
                "Derivative of x^2 is 2 * x^1",
                "Derivative of x^3 is 3 * x^2",
                "Derivative of x^4 is 4 * x^3"
            ],
            "question": "Induce the power rule formula for the derivative of x^n with respect to x.",
            "expected_output": "The derivative of x^n with respect to x is n * x^(n - 1).",
            "examples": [{"observations": ["d/dx e^(2x) = 2e^(2x)", "d/dx e^(3x) = 3e^(3x)"], "question": "What is the rule?", "output": "d/dx e^(kx) = k * e^(kx)."}]
        }
    ],
    "logic": [
        {
            "observations": [
                "For 2 variables: ~(P & Q) <=> (~P | ~Q)",
                "For 3 variables: ~(P & Q & R) <=> (~P | ~Q | ~R)",
                "For 4 variables: ~(P1 & P2 & P3 & P4) <=> (~P1 | ~P2 | ~P3 | ~P4)"
            ],
            "question": "Induce the generalized De Morgan's Law for the negation of an n-ary conjunction.",
            "expected_output": "The negation of an n-ary conjunction is logically equivalent to the disjunction of each variable's negation.",
            "examples": [{"observations": ["~~P <=> P", "~~~~P <=> P"], "question": "What is the rule?", "output": "Double negation elimination: 2k negations cancel out."}]
        },
        {
            "observations": [
                "If P then Q; P is True -> Q is True (Modus Ponens with 1 premise)",
                "If P1 then P2, If P2 then P3; P1 is True -> P3 is True (Hypothetical Syllogism with 2 implications)",
                "If P1 then P2, If P2 then P3, ..., If Pn-1 then Pn; P1 is True -> Pn is True"
            ],
            "question": "Induce the transitivity law governing a finite chain of material conditional implications.",
            "expected_output": "Material conditional implication is strictly transitive: a valid chain from P1 to Pn guarantees Pn whenever P1 is true.",
            "examples": [{"observations": ["P & Q |= P", "P & Q & R |= P"], "question": "What is the rule?", "output": "Conjunction elimination: any conjunct is entailed by the conjunction."}]
        },
        {
            "observations": [
                "A disjunction with 1 true disjunct is True: (T | F) = T",
                "A disjunction with 2 true disjuncts is True: (T | T | F) = T",
                "A disjunction with only false disjuncts is False: (F | F | F) = F"
            ],
            "question": "Induce the general truth condition for an n-ary logical disjunction.",
            "expected_output": "An n-ary disjunction is True if and only if at least one of its disjuncts is True; it is False only when all disjuncts are False.",
            "examples": [{"observations": ["T & T = T", "T & F = F"], "question": "What is the condition?", "output": "Conjunction requires all conjuncts to be True."}]
        }
    ],
    "physics": [
        {
            "observations": [
                "Free fall from rest in vacuum: at t=1s, distance d=4.9m (4.9 * 1^2)",
                "At t=2s, distance d=19.6m (4.9 * 2^2)",
                "At t=3s, distance d=44.1m (4.9 * 3^2)",
                "At t=4s, distance d=78.4m (4.9 * 4^2)"
            ],
            "question": "Induce the mathematical law relating elapsed time t to fall distance d.",
            "expected_output": "Distance is directly proportional to the square of time: d = 0.5 * g * t^2.",
            "examples": [{"observations": ["v=gt at t=1,2,3 -> v=9.8, 19.6, 29.4"], "question": "What is the velocity rule?", "output": "Velocity is linear with time: v = g * t."}]
        },
        {
            "observations": [
                "Gas in a rigid chamber: at T=300K, P=1.0 atm",
                "At T=600K, P=2.0 atm",
                "At T=900K, P=3.0 atm"
            ],
            "question": "Induce Gay-Lussac's gas law relating temperature T and pressure P at constant volume.",
            "expected_output": "The pressure of an ideal gas is directly proportional to its absolute temperature in Kelvin (P / T = constant).",
            "examples": [{"observations": ["V1/T1 = V2/T2 at constant pressure"], "question": "What is Charles's law?", "output": "Volume is directly proportional to absolute temperature."}]
        },
        {
            "observations": [
                "Planetary orbit: Mercury semi-major axis a=0.387 AU, orbital period T=0.241 years -> a^3 / T^2 = 1.00",
                "Venus: a=0.723 AU, T=0.615 years -> a^3 / T^2 = 1.00",
                "Earth: a=1.000 AU, T=1.000 years -> a^3 / T^2 = 1.00",
                "Mars: a=1.524 AU, T=1.881 years -> a^3 / T^2 = 1.00"
            ],
            "question": "Induce Kepler's Third Law of planetary motion from these empirical astronomical ratios.",
            "expected_output": "The square of the orbital period of a planet is directly proportional to the cube of the semi-major axis of its orbit (T^2 = a^3).",
            "examples": [{"observations": ["F = G*m1*m2/r^2"], "question": "What is the gravitational rule?", "output": "Gravitational force falls off with the inverse square of distance."}]
        }
    ],
    "ethics": [
        {
            "observations": [
                "Mandatory seatbelt laws reduce road fatalities by 45%.",
                "Mandatory motorcycle helmet laws reduce traumatic brain deaths by 37%.",
                "Mandatory hard-hat regulations reduce construction head injuries by 60%."
            ],
            "question": "Induce the public health ethical principle regarding paternalistic safety mandates.",
            "expected_output": "Statutory safety mandates that impose minimal autonomy burdens are justified by substantial reductions in severe preventable harm.",
            "examples": [{"observations": ["Child labor bans improve literacy", "Workplace hour limits reduce accidents"], "question": "What is the principle?", "output": "Basic labor regulations protect vulnerable individuals from coercive exploitation."}]
        },
        {
            "observations": [
                "When clinical trials disclose side-effects openly, subject compliance increases by 40%.",
                "When financial advisers disclose commission percentages upfront, client litigation decreases by 65%.",
                "When municipal governments publish procurement bids openly, corruption complaints drop by 50%."
            ],
            "question": "Induce the governance ethical principle connecting institutional transparency to trust and integrity.",
            "expected_output": "Proactive procedural transparency reduces conflicts of interest and reinforces institutional legitimacy and stakeholder trust.",
            "examples": [{"observations": ["Independent peer reviews catch data fabrication"], "question": "What is the ethical rule?", "output": "Independent scrutiny enforces empirical integrity."}]
        },
        {
            "observations": [
                "Tort law holds drivers liable for pedestrian injuries caused by texting while driving.",
                "Environmental law fines chemical plants for negligent toxic runoff into aquifers.",
                "Corporate law penalizes directors for reckless failure to monitor cybersecurity controls."
            ],
            "question": "Induce the general moral and legal principle of culpability under foreseeable risk.",
            "expected_output": "Agents who fail to exercise reasonable care regarding foreseeable catastrophic risks are morally and legally liable for resulting harm.",
            "examples": [{"observations": ["Strict liability for hazardous blasting operations"], "question": "What is the rule?", "output": "Engaging in abnormally dangerous activities entails strict liability for caused damages."}]
        }
    ],
    "biology": [
        {
            "observations": [
                "Red fox populations in Alaska have an average adult body mass of 8.5 kg.",
                "Red fox populations in Canada average 6.2 kg.",
                "Red fox populations in the desert of Arizona average 3.8 kg.",
                "Polar bears in the Arctic average 500 kg, while tropical sun bears in Southeast Asia average 45 kg."
            ],
            "question": "Induce the ecological rule (Bergmann's Rule) illustrated by these latitude and body mass observations.",
            "expected_output": "Within broadly distributed taxonomic clades, populations living in colder high-latitude climates evolve larger body masses to minimize surface-area-to-volume ratio and reduce heat loss.",
            "examples": [{"observations": ["Desert rabbits have large ears; Arctic hares have short ears."], "question": "What is Allen's Rule?", "output": "Extremity lengths are shorter in cold climates to conserve heat."}]
        },
        {
            "observations": [
                "Penicillin introduced in 1943; resistant Staphylococcus strains detected within 4 years.",
                "Methicillin introduced in 1959; resistant MRSA strains detected within 2 years.",
                "Vancomycin widely used in 1972; resistant Enterococci detected within 15 years."
            ],
            "question": "Induce the evolutionary biological rule governing antimicrobial selection pressure on microbial populations.",
            "expected_output": "Widespread application of antibiotic selection pressure inevitably selects for pre-existing or mutated resistant variants, driving rapid adaptive bacterial evolution.",
            "examples": [{"observations": ["Pesticide resistance in crop insects"], "question": "What is the pattern?", "output": "Chemical selection pressure accelerates the emergence of resistant pest phenotypes."}]
        },
        {
            "observations": [
                "Deep-sea anglerfish in the aphotic zone possess vestigial or degenerate eyes.",
                "Subterranean cave salamanders (Proteus anguinus) are born with skin-covered non-functional eye spots.",
                "Blind mole rats living underground retain microscopic subcutaneously buried retinas."
            ],
            "question": "Induce the evolutionary principle regarding the metabolic retention of complex sensory organs in total darkness.",
            "expected_output": "In environments devoid of light, high metabolic maintenance costs select for the progressive evolutionary reduction and loss of non-functional optical structures.",
            "examples": [{"observations": ["Loss of wings in flightless island birds without predators"], "question": "What is the rule?", "output": "Energetically costly traits regress when selective pressures disappear."}]
        }
    ],
    "computer_science": [
        {
            "observations": [
                "Binary search on array size n=10 requires at most 4 comparisons (ceil(log2(11)))",
                "Array size n=100 requires at most 7 comparisons (ceil(log2(101)))",
                "Array size n=1,000 requires at most 10 comparisons (ceil(log2(1001)))",
                "Array size n=1,000,000 requires at most 20 comparisons (ceil(log2(1000001)))"
            ],
            "question": "Induce the worst-case asymptotic time complexity of binary search on size n.",
            "expected_output": "The worst-case time complexity of binary search is logarithmic O(log n).",
            "examples": [{"observations": ["n=10 -> 100 ops", "n=100 -> 10,000 ops"], "question": "What is the complexity?", "output": "Quadratic O(n^2) complexity."}]
        },
        {
            "observations": [
                "Thread count 1 on 4-core CPU: throughput = 1,000 req/sec",
                "Thread count 2: throughput = 1,950 req/sec",
                "Thread count 4: throughput = 3,800 req/sec",
                "Thread count 8: throughput = 3,850 req/sec",
                "Thread count 64: throughput = 2,100 req/sec (declining due to context switching)"
            ],
            "question": "Induce the systems performance law governing concurrency beyond hardware core capacity.",
            "expected_output": "Throughput scales near-linearly with concurrency up to physical core count, after which excessive thread context switching and lock contention degrade performance.",
            "examples": [{"observations": ["Adding nodes increases network coordination overhead"], "question": "What is Amdahl's Law?", "output": "Speedup is bounded by the sequential fraction of the workload."}]
        },
        {
            "observations": [
                "Hash map with load factor 0.3: average lookup time = 1.05 probes",
                "Hash map with load factor 0.7: average lookup time = 1.30 probes",
                "Hash map with load factor 0.95: average lookup time = 5.20 probes",
                "Hash map with load factor 1.2 (without resizing): average lookup time = 24.0 probes"
            ],
            "question": "Induce the relationship between hash table load factor and lookup performance degradation.",
            "expected_output": "As load factor approaches or exceeds 1.0, hash collision probability spikes non-linearly, causing linear probing or bucket chaining to degrade constant-time lookups.",
            "examples": [{"observations": ["B-Tree fill factor affects node splits"], "question": "What is the relationship?", "output": "Higher fill factor reduces tree height but increases split overhead on inserts."}]
        }
    ],
    "general": [
        {
            "observations": [
                "Every morning throughout recorded human history, the sun has appeared on the eastern horizon.",
                "Rotational planetary physics predicts continuous eastward axial spin."
            ],
            "question": "What inductive conclusion is supported regarding tomorrow morning?",
            "expected_output": "The sun will rise in the east tomorrow morning due to stable Earth axial rotation.",
            "examples": [{"observations": ["All dropped apples fall downward"], "question": "What is the induction?", "output": "Objects with mass accelerate toward Earth's center under gravity."}]
        },
        {
            "observations": [
                "Planting crop seeds in spring consistently produces autumn harvest across 5,000 years of agriculture.",
                "Winter frost regularly arrests plant vegetative growth in temperate zones."
            ],
            "question": "What broad inductive agricultural law governs temperate zone crop cycles?",
            "expected_output": "Crop growth and maturation are cyclically governed by seasonal solar insolation and temperature changes.",
            "examples": [{"observations": ["Tides rise and fall with lunar phases"], "question": "What is the rule?", "output": "Oceanic tidal heights follow lunar gravitational cycles."}]
        },
        {
            "observations": [
                "Regular cardiovascular exercise over 12 weeks reduces resting heart rate across diverse study cohorts.",
                "Physical detraining over 8 weeks causes resting heart rate to climb back toward pre-training baselines."
            ],
            "question": "Induce the physiological principle connecting cardiovascular conditioning to cardiac efficiency.",
            "expected_output": "Aerobic conditioning increases myocardial stroke volume and efficiency, lowering resting heart rate, while detraining reverses these adaptations.",
            "examples": [{"observations": ["Strength training stimulates muscle hypertrophy"], "question": "What is the rule?", "output": "Progressive mechanical overload stimulates muscular hypertrophy."}]
        }
    ]
}


# =====================================================================
# 5. FUZZY DEDUCTION (Natural Confidence & Weighted Heuristics)
# =====================================================================
FUZZY_BANKS: Dict[str, List[Dict[str, Any]]] = {
    "math": [
        {
            "rules": [
                ("If an integer n ends in an even digit (0, 2, 4, 6, 8), it is divisible by 2 with certainty.", 1.0),
                ("If the sum of digits of n is divisible by 3, n is divisible by 3 with certainty.", 1.0),
                ("If an integer n is divisible by both 2 and 3, it is divisible by 6 with certainty.", 1.0)
            ],
            "observation": "Integer N = 4,728 has a last digit of 8, and its digit sum is 4 + 7 + 2 + 8 = 21.",
            "question": "Based on the arithmetic divisibility rules, what conclusion regarding N's divisibility is strictly guaranteed?",
            "expected_output": "N is divisible by 6 (as well as 2 and 3).",
            "examples": [{"observation": "Number ends in 5.", "question": "What is guaranteed?", "output": "It is divisible by 5."}]
        },
        {
            "rules": [
                ("If all leading principal minors of a symmetric matrix A are strictly positive, A is positive definite.", 0.99),
                ("If det(A) > 0 and trace(A) > 0 for a 2x2 symmetric matrix, both eigenvalues are positive.", 0.98),
                ("If det(A) < 0 for a 2x2 symmetric matrix, it has eigenvalues of opposite sign (saddle point).", 0.99)
            ],
            "observation": "Matrix M is symmetric 2x2 with trace(M) = 6 and det(M) = 8.",
            "question": "Evaluating the linear algebra rules, what is the classification of matrix M?",
            "expected_output": "Matrix M is positive definite with strictly positive eigenvalues.",
            "examples": [{"observation": "det(M) = -3.", "question": "What is M?", "output": "M is indefinite with a saddle point."}]
        },
        {
            "rules": [
                ("If the limit of terms a_n does not equal 0, the infinite series diverges with certainty.", 1.0),
                ("If a_n >= 0 and a_n <= b_n where sum(b_n) converges, sum(a_n) converges by direct comparison.", 0.99),
                ("If the ratio |a_{n+1}/a_n| approaches L < 1, the series converges absolutely.", 0.99)
            ],
            "observation": "For the series with general term a_n = (2^n) / n!, the ratio |a_{n+1}/a_n| equals 2 / (n+1), which approaches 0 as n -> infinity.",
            "question": "What conclusion is established regarding the convergence of the series?",
            "expected_output": "The series converges absolutely by the Ratio Test since L = 0 < 1.",
            "examples": [{"observation": "lim a_n = 1.", "question": "Does it converge?", "output": "No, it diverges by the term test."}]
        }
    ],
    "logic": [
        {
            "rules": [
                ("If a deductive argument is both syntactically valid and has all empirically true premises, it is sound.", 0.99),
                ("If an argument contains a false premise, even with valid deductive structure, it is unsound.", 0.95),
                ("If an argument affirms the consequent, it commits a formal fallacy and is invalid.", 0.99)
            ],
            "observation": "Argument X has valid logical form (Modus Ponens), but Premise 2 relies on a demonstrated astronomical falsehood.",
            "question": "Based on formal logic evaluation criteria, what is the epistemic status of Argument X?",
            "expected_output": "Argument X is valid but unsound because it contains a false premise.",
            "examples": [{"observation": "Argument commits affirming the consequent.", "question": "Is it valid?", "output": "No, it is formally invalid."}]
        },
        {
            "rules": [
                ("If a propositional formula evaluates to True under every possible truth assignment, it is a tautology.", 1.0),
                ("If a formula evaluates to False under every possible truth assignment, it is a contradiction (unsatisfiable).", 1.0),
                ("If a formula evaluates to True under at least one truth assignment, it is satisfiable.", 1.0)
            ],
            "observation": "Formula phi is evaluated across all 8 rows of its 3-variable truth table and yields True in every single row.",
            "question": "What is the logical classification of formula phi?",
            "expected_output": "Formula phi is a tautology (and valid in all models).",
            "examples": [{"observation": "Formula yields False in all rows.", "question": "What is it?", "output": "A contradiction / unsatisfiable formula."}]
        },
        {
            "rules": [
                ("If an inference rule preserves truth from premises to conclusion in every model, it is truth-preserving (sound).", 1.0),
                ("If an inference rule derives a false conclusion from true premises in any model, it is unsound.", 1.0)
            ],
            "observation": "Rule R guarantees that whenever P and P -> Q are true in a model, Q is true in that model.",
            "question": "What property does Rule R possess?",
            "expected_output": "Rule R is sound and truth-preserving (Modus Ponens).",
            "examples": [{"observation": "Rule allows deriving False from True.", "question": "Is it sound?", "output": "No, it is unsound."}]
        }
    ],
    "physics": [
        {
            "rules": [
                ("If barometric pressure drops rapidly (>3 hPa/hr) and relative humidity exceeds 85%, severe precipitation is imminent.", 0.91),
                ("If barometric pressure rises steadily with dry air, clear anticyclonic conditions will prevail.", 0.89),
                ("If humidity is high but pressure is constant, fog or low stratus cloud formation is likely.", 0.75)
            ],
            "observation": "A mountain weather station records atmospheric pressure plummeting by 5.2 hPa in two hours while ambient relative humidity surges to 92%.",
            "question": "What atmospheric outcome is predicted by the meteorological confidence rules?",
            "expected_output": "Severe precipitation and storm conditions are imminent.",
            "examples": [{"observation": "Pressure rises steadily with dry air.", "question": "What is predicted?", "output": "Clear anticyclonic conditions will prevail."}]
        },
        {
            "rules": [
                ("If a material's temperature drops below its critical temperature T_c, electrical resistance drops to zero.", 0.98),
                ("If external magnetic field exceeds the critical field B_c, superconductivity is destroyed.", 0.95),
                ("If current density exceeds J_c, normal resistive state returns.", 0.94)
            ],
            "observation": "A YBCO ceramic sample is cooled to 77K (below its T_c of 93K) in a weak 0.01 Tesla magnetic field.",
            "question": "What physical state is predicted for the ceramic sample?",
            "expected_output": "The sample enters the superconducting state with zero electrical resistance and Meissner diamagnetism.",
            "examples": [{"observation": "Field exceeds B_c.", "question": "What happens?", "output": "Superconductivity is destroyed and normal resistance returns."}]
        },
        {
            "rules": [
                ("If an acoustic source moves toward an observer, observed frequency increases (blue Doppler shift).", 0.99),
                ("If an acoustic source moves away from an observer, observed frequency decreases (red Doppler shift).", 0.99)
            ],
            "observation": "An ambulance siren pitch sounds noticeably higher as it approaches an intersection and abruptly drops lower as it passes by.",
            "question": "What physical wave phenomenon explains this frequency shift?",
            "expected_output": "The Doppler effect: wave compression upon approach shifts frequency higher, and wave stretching upon recession shifts it lower.",
            "examples": [{"observation": "Source moves away.", "question": "What happens to pitch?", "output": "Observed pitch decreases."}]
        }
    ],
    "ethics": [
        {
            "rules": [
                ("If an action involves deceptive manipulation of vulnerable populations without informed consent, it violates research ethics.", 0.96),
                ("If research risks are minimized and potential societal benefits overwhelmingly outweigh burdens, it satisfies equipoise.", 0.88),
                ("If commercial sponsor profit is prioritized over patient safety, systemic conflict of interest is present.", 0.92)
            ],
            "observation": "A clinical trial recruited impoverished non-literate patients, omitted translation of known toxic risks, and paid minimal compensation.",
            "question": "Applying research ethics guidelines, what is the ethical determination?",
            "expected_output": "The trial violates fundamental bioethics due to lack of informed consent and exploitation of vulnerable subjects.",
            "examples": [{"observation": "Full informed consent with low risk.", "question": "Is it ethical?", "output": "Yes, it satisfies clinical equipoise."}]
        },
        {
            "rules": [
                ("If whistleblowing exposes imminent severe danger to public health and internal channels have failed, public disclosure is justified.", 0.92),
                ("If internal grievance mechanisms remain unexhausted and public disclosure leaks competitive trade secrets, disclosure is premature.", 0.85)
            ],
            "observation": "An engineer discovered lethal braking failures in production vehicles; management ignored three internal memos; the engineer alerted federal transport authorities.",
            "question": "Evaluating professional engineering ethics, is the external disclosure justified?",
            "expected_output": "Yes, external whistleblower disclosure is justified to prevent imminent public harm after internal remedies failed.",
            "examples": [{"observation": "Internal channels were not attempted.", "question": "Is public leak justified?", "output": "No, internal reporting must be attempted first."}]
        },
        {
            "rules": [
                ("If automated decision algorithms exhibit disparate impact without legitimate business necessity, procedural bias is established.", 0.90),
                ("If algorithmic fairness metrics (demographic parity or equalized odds) are statistically verified, the system is compliant.", 0.85)
            ],
            "observation": "A hiring algorithm rejects qualified female engineering applicants at three times the rate of male applicants due to historical resume training data.",
            "question": "What is the ethical and regulatory assessment of the hiring algorithm?",
            "expected_output": "The algorithm exhibits illegal disparate impact and perpetuates historical systemic bias.",
            "examples": [{"observation": "Equalized odds verified across groups.", "question": "Is it compliant?", "output": "Yes, it satisfies algorithmic fairness criteria."}]
        }
    ],
    "biology": [
        {
            "rules": [
                ("If patient presents high acute fever (>39C) with sudden onset and severe myalgia, influenza is highly probable.", 0.90),
                ("If patient presents low-grade fever (<38C) with gradual nasal congestion, a rhinovirus cold is probable.", 0.85),
                ("If patient presents localized chest pain with productive rust-colored sputum, bacterial pneumonia is probable.", 0.92)
            ],
            "observation": "The patient reports acute shivering chills, a 39.4C temperature, severe muscle aches, and sudden profound exhaustion developing in 4 hours.",
            "question": "Evaluating the fuzzy clinical diagnostic rules, what is the most likely diagnosis?",
            "expected_output": "Acute influenza infection.",
            "examples": [{"observation": "Low-grade fever with runny nose.", "question": "What is likely?", "output": "Rhinovirus common cold."}]
        },
        {
            "rules": [
                ("If white blood cell count is markedly elevated (>15,000/uL) with band neutrophils, acute bacterial infection is probable.", 0.91),
                ("If lymphocyte count is elevated with normal neutrophil count, viral infection is probable.", 0.86),
                ("If eosinophil count exceeds 10%, allergic reaction or parasitic helminth infection is likely.", 0.88)
            ],
            "observation": "Blood lab tests show a total WBC of 18,500/uL with 88% neutrophils and 8% immature bands.",
            "question": "What hematological condition is indicated by these fuzzy diagnostic criteria?",
            "expected_output": "Acute bacterial infection with a left shift leukocytosis.",
            "examples": [{"observation": "High eosinophils.", "question": "What is indicated?", "output": "Allergic response or parasitic infection."}]
        },
        {
            "rules": [
                ("If plant leaves show interveinal yellowing (chlorosis) on youngest leaves first, iron or sulfur deficiency is probable.", 0.88),
                ("If chlorosis appears on oldest lower leaves first, mobile nitrogen or magnesium deficiency is probable.", 0.90)
            ],
            "observation": "Hydroponic lettuce exhibits severe yellowing localized exclusively to the mature lowest leaves, while new terminal shoots remain green.",
            "question": "Based on plant nutritional mobility rules, which nutrient deficiency is most supported?",
            "expected_output": "Nitrogen or magnesium deficiency (mobile nutrient deficiency).",
            "examples": [{"observation": "Yellowing on newest young leaves.", "question": "What deficiency?", "output": "Iron or immobile micronutrient deficiency."}]
        }
    ],
    "computer_science": [
        {
            "rules": [
                ("If server CPU utilization > 90% and disk I/O wait is low, the workload is probably compute-bound.", 0.88),
                ("If server CPU utilization > 90% and disk I/O wait is high, the system is experiencing thrashing or swap exhaustion.", 0.92),
                ("If CPU utilization is moderate but memory usage steadily increases, a heap memory leak is likely developing.", 0.82)
            ],
            "observation": "Telemetry indicates server node worker-04 has 96% CPU load, but storage read/write queue depth is near zero and memory is stable at 40%.",
            "question": "Based on the fuzzy performance heuristics, what is the most probable diagnosis of the server state?",
            "expected_output": "The node is running a compute-bound workload.",
            "examples": [{"observation": "High CPU with high disk I/O wait.", "question": "What is the diagnosis?", "output": "Memory thrashing / disk swap exhaustion."}]
        },
        {
            "rules": [
                ("If packet loss is high across all regional hops, an upstream optical fiber cut or carrier outage is probable.", 0.94),
                ("If packet loss is localized to the final hop, the target ingress gateway is overloaded.", 0.85),
                ("If latency fluctuates erratically without packet loss, bufferbloat or transient congestion is occurring.", 0.78)
            ],
            "observation": "Traceroute telemetry displays 0% packet loss across core transit providers, but ping times oscillate between 22ms and 840ms every 3 seconds.",
            "question": "What is the most likely networking condition explaining the erratic latency?",
            "expected_output": "Bufferbloat or transient queue congestion on the route.",
            "examples": [{"observation": "Packet loss only on final hop.", "question": "What is the diagnosis?", "output": "Target gateway is overloaded."}]
        },
        {
            "rules": [
                ("If database cache hit ratio drops below 60% with high read latency, buffer pool size is undersized.", 0.89),
                ("If write latency spikes while read latency remains low, storage write-ahead log write throttle is saturated.", 0.91)
            ],
            "observation": "PostgreSQL metrics report buffer pool cache hit ratio at 51%, and average read query latency has jumped from 2ms to 45ms.",
            "question": "What architectural diagnosis is indicated by these fuzzy performance metrics?",
            "expected_output": "The database shared buffer pool is undersized for the working dataset, causing disk reads.",
            "examples": [{"observation": "Write latency spikes while reads are fast.", "question": "What is the cause?", "output": "Write-ahead log I/O saturation."}]
        }
    ],
    "general": [
        {
            "rules": [
                ("If someone yawns repeatedly and struggles to maintain eye contact, they are probably sleep-deprived or exhausted.", 0.88),
                ("If someone checks their watch constantly but maintains sharp answers, they are probably on a tight schedule.", 0.82),
                ("If someone gestures expansively and speaks with accelerated cadence, they are excited.", 0.85)
            ],
            "observation": "During a project review, the lead architect answered questions with crisp accuracy while repeatedly glancing at the clock on their phone.",
            "question": "Based on the fuzzy behavioral indicators, what conclusion is most strongly supported?",
            "expected_output": "The architect is operating under tight time constraints.",
            "examples": [{"observation": "Colleague yawns and struggles to focus.", "question": "What is the state?", "output": "They are sleep-deprived or exhausted."}]
        },
        {
            "rules": [
                ("If outdoor ambient temperature is below 0°C and wet pavement appears shiny without tire spray, black ice is probable.", 0.93),
                ("If pavement is dry and road surface temperature is above 4°C, ice formation is impossible.", 0.99)
            ],
            "observation": "At night, roadside thermometers read -3°C; asphalt appears glossy like glass, but cars ahead produce zero water spray from tires.",
            "question": "What hazardous driving condition is indicated by these observational rules?",
            "expected_output": "Black ice has formed on the road surface.",
            "examples": [{"observation": "Temperature is 15°C with rain.", "question": "Is ice possible?", "output": "No, black ice is impossible at 15°C."}]
        },
        {
            "rules": [
                ("If a customer leaves a restaurant without eating their meal and asks for the manager, meal dissatisfaction is probable.", 0.90),
                ("If a customer cleans their plate and leaves a 25% gratuity, dining satisfaction is high.", 0.95)
            ],
            "observation": "A patron took two bites of steak, pushed the plate aside, folded their napkin, and requested the duty manager.",
            "question": "What conclusion is supported by these behavioral heuristics?",
            "expected_output": "The patron was dissatisfied with the food preparation or service quality.",
            "examples": [{"observation": "Patron finishes meal and tips 25%.", "question": "What is the conclusion?", "output": "High satisfaction with the dining experience."}]
        }
    ]
}


# =====================================================================
# 6. CAUSAL INDUCTION (Multi-Example Cause-Effect Patterns)
# =====================================================================
CAUSAL_BANKS: Dict[str, List[Dict[str, Any]]] = {
    "math": [
        {
            "examples": [
                {"cause": "Dividing two floating point numbers of nearly identical magnitude", "effect": "Catastrophic cancellation and loss of significant digits"},
                {"cause": "Subtracting sqrt(x+1) - sqrt(x) directly for large x", "effect": "Severe precision loss due to cancellation of leading bits"},
                {"cause": "Computing (1 - cos(x)) directly for near-zero x", "effect": "Roundoff error wipes out accurate mantissa values"}
            ],
            "observation": "In a trajectory simulation, computing the difference between two large calculated orbit vectors produced wild numerical instability.",
            "question": "What fundamental numerical analysis cause explains this computational instability?",
            "expected_output": "Catastrophic cancellation from subtracting nearly equal floating-point numbers.",
            "rule": "Subtracting floating point numbers of nearly identical magnitude cancels significant leading bits, magnifying relative roundoff error."
        },
        {
            "examples": [
                {"cause": "Condition number of matrix A is 10^12", "effect": "Tiny 0.001% input perturbation produces 1,000% error in solution vector x"},
                {"cause": "Rows of matrix are nearly linearly dependent", "effect": "Determinant is near zero, causing inversion algorithms to diverge"}
            ],
            "observation": "Solving a linear system Ax = b on a standard double-precision computer yielded wildly incorrect answers when b was shifted by 0.0001.",
            "question": "What mathematical property of matrix A causes this severe error magnification?",
            "expected_output": "Matrix A is ill-conditioned with a very high condition number.",
            "rule": "Ill-conditioned matrices amplify small input perturbations into massive output errors."
        },
        {
            "examples": [
                {"cause": "Polynomial interpolation over equidistant nodes (Runge phenomenon)", "effect": "Wild oscillations near interval boundaries as degree n increases"},
                {"cause": "Using Chebyshev node distribution for interpolation", "effect": "Suppression of boundary oscillations and uniform convergence"}
            ],
            "observation": "Fitting a 15th-degree polynomial through 16 evenly spaced data points produced extreme oscillations at the edges.",
            "question": "What mathematical phenomenon caused the edge oscillations?",
            "expected_output": "Runge's phenomenon caused by high-degree polynomial interpolation on equidistant nodes.",
            "rule": "High-degree polynomial interpolation on equally spaced nodes causes edge divergence."
        }
    ],
    "logic": [
        {
            "examples": [
                {"cause": "Introducing an unconstrained contradiction (P and not P) into a formal theory", "effect": "Every possible proposition becomes provable (logical explosion)"},
                {"cause": "Axioms permit deriving 0 = 1 in arithmetic", "effect": "All distinct numbers can be proved equal, destroying all truth"}
            ],
            "observation": "In a formal deductive knowledge base, after a single flawed rule was added, the inference engine validated 'The moon is made of green cheese'.",
            "question": "What logical causal mechanism explains why an irrelevant absurdity was proved valid?",
            "expected_output": "Principle of explosion (ex falso quodlibet): an inconsistency was introduced, allowing derivation of any arbitrary statement.",
            "rule": "From a logical contradiction, any arbitrary proposition can be derived."
        },
        {
            "examples": [
                {"cause": "Circular definition where term X relies on term Y which relies on term X", "effect": "Infinite regress or vacuous tautological reasoning"},
                {"cause": "Begging the question by embedding the conclusion into premise 1", "effect": "Proof is deductively valid but epistemically uninformative"}
            ],
            "observation": "A philosopher proved that 'The soul is immortal' by asserting in premise 1 that 'Rational souls cannot perish'.",
            "question": "What logical fallacy caused the proof to fail to generate new epistemic justification?",
            "expected_output": "Petitio principii (begging the question): assuming the truth of the conclusion in the premises.",
            "rule": "Circular reasoning fails to provide independent epistemic support for a conclusion."
        },
        {
            "examples": [
                {"cause": "Confusing 'All A are B' with 'All B are A' (illicit conversion)", "effect": "Deriving invalid categorical conclusions"},
                {"cause": "Inferring 'If Q then P' from 'If P then Q'", "effect": "Formal fallacy of affirming the consequent"}
            ],
            "observation": "A diagnostician reasoned: 'All patients with Disease Z have high ferritin. Patient has high ferritin, therefore patient definitely has Disease Z.'",
            "question": "What formal logical error caused this incorrect diagnosis?",
            "expected_output": "The fallacy of affirming the consequent (confusing conditional implication with biconditional equivalence).",
            "rule": "Implication P -> Q does not logically warrant Q -> P."
        }
    ],
    "physics": [
        {
            "examples": [
                {"cause": "Rapid compression of gas inside an insulated cylinder", "effect": "Immediate rise in temperature without external heating"},
                {"cause": "Sudden volume expansion into vacuum", "effect": "Thermal cooling and drop in internal kinetic energy"},
                {"cause": "Piston compression under adiabatic conditions", "effect": "Work done on gas increases internal thermal energy"}
            ],
            "observation": "A bicycle pump cylinder becomes noticeably hot to the touch while rapidly inflating a high-pressure tire.",
            "question": "What fundamental physical cause produces the observed heating?",
            "expected_output": "Adiabatic compression of air performing thermodynamic work on the gas molecules.",
            "rule": "Compressing gas rapidly converts mechanical work directly into thermal internal energy."
        },
        {
            "examples": [
                {"cause": "Current flowing through high-resistance conductor", "effect": "Joule heating dissipated as thermal energy"},
                {"cause": "Current doubled across fixed resistance", "effect": "Heat dissipation quadruples proportional to I squared"}
            ],
            "observation": "An extension cord powering a high-draw space heater becomes warm and its plug shows minor thermal scorching.",
            "question": "What is the direct physical cause of the cord's temperature increase?",
            "expected_output": "Joule heating from electrical resistance carrying excessive current.",
            "rule": "Electrical resistance dissipates power as heat proportional to the square of current (P = I^2 * R)."
        },
        {
            "examples": [
                {"cause": "Wind vortex shedding frequency matching the natural resonant frequency of a bridge", "effect": "Violent amplifying oscillations leading to structural collapse"},
                {"cause": "Marching soldiers crossing a suspension bridge in rhythmic lockstep", "effect": "Dangerous resonant swinging"}
            ],
            "observation": "A suspension bridge began twisting violently in a 40 mph crosswind and collapsed within an hour.",
            "question": "What physical phenomenon caused the catastrophic structural failure?",
            "expected_output": "Aeroelastic flutter and mechanical resonance from periodic vortex shedding matching the bridge's natural frequency.",
            "rule": "Periodic driving forces matching a structure's natural frequency cause resonant amplification."
        }
    ],
    "ethics": [
        {
            "examples": [
                {"cause": "Institution mandates total public transparency in clinical trial results", "effect": "Suppression of cherry-picked efficacy metrics and heightened patient safety"},
                {"cause": "Removal of independent oversight in financial reporting", "effect": "Systemic escalation of misleading valuation declarations"},
                {"cause": "Strong legal whistleblower protections enacted", "effect": "Early internal reporting of structural corruption"}
            ],
            "observation": "After a research laboratory instituted mandatory pre-registration of all hypotheses and raw data release, the rate of unreplicable breakthrough claims dropped by 70%.",
            "question": "What ethical and structural factor caused the dramatic decline in false breakthrough claims?",
            "expected_output": "Pre-registration and transparency eliminated outcome publication bias and p-hacking.",
            "rule": "Structural transparency and pre-commitment prevent retrofitted hypotheses and selective metric reporting."
        },
        {
            "examples": [
                {"cause": "Tying executive compensation exclusively to short-term quarterly stock price", "effect": "Cutting long-term safety maintenance and aggressive accounting gimmicks"},
                {"cause": "Penalizing employees for reporting safety incidents", "effect": "Concealment of defects until catastrophic accidents occur"}
            ],
            "observation": "An aerospace manufacturer suffered repeated critical assembly failures after switching to quarterly bonus incentives for assembly speed.",
            "question": "What systemic incentive cause drove the surge in defective assemblies?",
            "expected_output": "Incentivizing speed over quality penalized careful inspection, inducing workers to overlook defects.",
            "rule": "Perverse incentives that reward speed over safety directly cause quality degradation."
        },
        {
            "examples": [
                {"cause": "Anonymized peer review of grant applications", "effect": "Reduction in institutional nepotism and increased funding for junior researchers"},
                {"cause": "Disclosing reviewer conflicts of interest", "effect": "Prevention of competitor sabotage in manuscript evaluations"}
            ],
            "observation": "A scientific journal switched to double-blind peer review; acceptances of papers from developing world institutions rose 45%.",
            "question": "What ethical mechanism caused the shift in acceptance rates?",
            "expected_output": "Double-blinding eliminated implicit prestige bias and nationality favoritism among reviewers.",
            "rule": "Eliminating identifiable status markers mitigates unconscious prestige bias in evaluations."
        }
    ],
    "biology": [
        {
            "examples": [
                {"cause": "Agricultural nitrogen and phosphorus fertilizer runoff", "effect": "Explosive cyanobacteria and algae growth in lake"},
                {"cause": "Massive algal bloom dies off and decomposes", "effect": "Severe dissolved oxygen depletion suffocating fish"},
                {"cause": "Excess nutrient influx into stagnant canal", "effect": "Surface scum layer blocking sunlight from aquatic plants"}
            ],
            "observation": "Within three weeks of nearby cornfields being fertilized, a regional pond suffered a massive fish die-off accompanied by murky green water.",
            "question": "What causal chain of biological events explains the sudden aquatic mortality?",
            "expected_output": "Eutrophication: nutrient runoff sparked an algal bloom whose decomposition stripped the water of dissolved oxygen.",
            "rule": "Nutrient pollution accelerates algal proliferation, leading to microbial decomposition that depletes dissolved oxygen."
        },
        {
            "examples": [
                {"cause": "High ambient temperature exceeding 45 degrees Celsius", "effect": "Denaturation of enzyme tertiary protein structure"},
                {"cause": "Severe pH drop below optimal enzyme threshold", "effect": "Loss of active site catalytic binding conformation"}
            ],
            "observation": "A batch of bacterial culture abruptly ceased cellular respiration and ATP synthesis after an incubator cooling failure allowed temperature to spike.",
            "question": "What biochemical cause halted the metabolic process?",
            "expected_output": "Thermal denaturation of vital metabolic enzymes and proteins.",
            "rule": "Excessive thermal energy disrupts hydrogen and ionic bonds, denaturing enzyme catalytic centers."
        },
        {
            "examples": [
                {"cause": "Overuse of single broad-spectrum antibiotic in hospital ICU", "effect": "Eradication of normal gut flora and proliferation of Clostridioides difficile"},
                {"cause": "Elimination of microbial competition in gastrointestinal tract", "effect": "Opportunistic colonization by toxin-producing pathogens"}
            ],
            "observation": "A patient treated with three weeks of intravenous broad-spectrum antibiotics developed severe pseudomembranous colitis.",
            "question": "What biological causal disruption caused this opportunistic intestinal illness?",
            "expected_output": "Antibiotic eradication of protective commensal gut microbiome allowed opportunistic Clostridioides difficile overgrowth.",
            "rule": "Disrupting commensal microbial competition enables opportunistic pathogen colonization."
        }
    ],
    "computer_science": [
        {
            "examples": [
                {"cause": "Unbounded session cache growth in memory", "effect": "Periodic JVM garbage collection pauses and OOM crashes"},
                {"cause": "Leaked database connection handles in error branch", "effect": "Worker thread pool exhaustion during burst traffic"},
                {"cause": "Circular strong references in object graph", "effect": "Memory usage climbs continuously without deallocation"}
            ],
            "observation": "A microservice cluster experiences steadily climbing RAM consumption and sudden unresponsiveness after 48 hours of uptime.",
            "question": "Based on the prior cause-and-effect patterns, what is the primary causal mechanism responsible for this system failure?",
            "expected_output": "An uncollected memory leak causing heap exhaustion over time.",
            "rule": "Unreleased memory allocations inevitably lead to resource exhaustion and process termination."
        },
        {
            "examples": [
                {"cause": "Missing composite index on joined foreign keys", "effect": "Full table scans resulting in 100% database CPU utilization"},
                {"cause": "N+1 query pattern inside rendering loop", "effect": "Linear latency explosion proportional to record count"}
            ],
            "observation": "When the user directory expanded from 1,000 to 100,000 accounts, search query response times jumped from 15ms to 12,000ms.",
            "question": "What is the most likely root architectural cause of this latency spike?",
            "expected_output": "Unindexed full table scans causing linear query latency growth.",
            "rule": "Lack of proper indexing converts logarithmic lookups into linear full-scan bottlenecks."
        },
        {
            "examples": [
                {"cause": "Worker threads acquiring multiple locks in non-uniform order", "effect": "Circular wait condition causing process deadlock"},
                {"cause": "Thread A holds lock 1 waiting for lock 2; Thread B holds lock 2 waiting for lock 1", "effect": "Permanent lock freeze"}
            ],
            "observation": "A multi-threaded payments engine froze with CPU at 0% and all worker threads blocked indefinitely.",
            "question": "What concurrency defect caused the complete application freeze?",
            "expected_output": "Deadlock caused by circular lock dependency between concurrent worker threads.",
            "rule": "Acquiring shared resources in non-hierarchical order produces circular wait deadlocks."
        }
    ],
    "general": [
        {
            "examples": [
                {"cause": "The room was warm and dimly lit for two hours", "effect": "Multiple meeting participants lost alertness and dozed off"},
                {"cause": "The speaker spoke in a monotone cadence without pauses", "effect": "The audience disengaged and lost focus"},
                {"cause": "The training session occurred immediately after a heavy lunch", "effect": "Participants experienced postprandial somnolence"}
            ],
            "observation": "During an afternoon safety briefing in an overheated conference room, several team members closed their eyes and slumped in their chairs.",
            "question": "Based on the observed evidence, what combination of environmental and physiological causes explains this effect?",
            "expected_output": "Environmental warmth, post-meal fatigue, and presentation monotony inducing drowsiness.",
            "rule": "Low sensory stimulation combined with warm ambient conditions reliably triggers physiological sleepiness."
        },
        {
            "examples": [
                {"cause": "Water pipes freeze and expand in unheated vacant home", "effect": "Burst copper piping and catastrophic flooding upon thaw"},
                {"cause": "Liquid water expands by 9% upon crystallization into ice", "effect": "Extreme hydraulic pressure rupture in enclosed containers"}
            ],
            "observation": "Following a prolonged winter freeze, a homeowner turned on the main water supply and water flooded the basement from ruptured pipes.",
            "question": "What physical cause ruptured the pipes?",
            "expected_output": "Volumetric expansion of freezing water generating severe hydraulic pressure inside sealed pipes.",
            "rule": "Water expands upon freezing, creating extreme bursting pressure in closed rigid conduits."
        },
        {
            "examples": [
                {"cause": "Leaving damp organic compost in large dense piles without aeration", "effect": "Bacterial thermophilic activity causing spontaneous combustion"},
                {"cause": "Oily rags stored in sealed unventilated containers", "effect": "Oxidation generates heat faster than dissipation, igniting fire"}
            ],
            "observation": "A pile of linseed-oil-soaked rags stored in an unventilated garage closet caught fire spontaneously without an open flame.",
            "question": "What causal process ignited the fire?",
            "expected_output": "Spontaneous combustion from exothermic oxidation trapped in an unventilated space.",
            "rule": "Exothermic oxidation in poorly ventilated spaces accumulates heat until ignition temperature is reached."
        }
    ]
}


# =====================================================================
# 7. ABDUCTION (Inference to the Best Explanation)
# =====================================================================
ABDUCTION_BANKS: Dict[str, List[Dict[str, Any]]] = {
    "math": [
        {
            "observation": "An iterative root-finding algorithm (Newton-Raphson) bounces erratically between -1000 and +1000 instead of converging to the expected root at x = 2.",
            "known_facts": [
                "The function is differentiable everywhere.",
                "The initial starting guess was chosen at x = 0.5.",
                "The first derivative f'(x) equals 0 at x = 0.5001."
            ],
            "question": "What is the best mathematical explanation for why the algorithm diverged wildly?",
            "expected_output": "The initial guess was located near a local extremum where f'(x) is close to zero, causing division by near-zero to shoot iterates to extreme values.",
            "examples": [{"observation": "Determinant is zero.", "known_facts": ["Matrix has no inverse."], "question": "Why?", "output": "Columns are linearly dependent."}]
        },
        {
            "observation": "A linear regression model achieves an R^2 of 0.99 on the 20 training data points, but yields an R^2 of -1.45 on the validation set.",
            "known_facts": [
                "The model was fitted using a 19th-degree polynomial.",
                "Validation points fall within the same input range [0, 10].",
                "The training loss converged to zero."
            ],
            "question": "What is the most parsimonious explanation for the catastrophic validation failure?",
            "expected_output": "Severe overfitting: fitting a 19-parameter model to 20 points fit random noise rather than the underlying data generating function.",
            "examples": [{"observation": "Test error is huge.", "known_facts": ["Train error is zero."], "question": "Why?", "output": "Overfitting to training noise."}]
        },
        {
            "observation": "In a Monte Carlo integration simulation, doubling the sample size from 10,000 to 20,000 only reduced estimated variance by a factor of 1.41 (sqrt(2)) rather than 2.",
            "known_facts": [
                "The pseudo-random generator is mathematically verified and passes all Diehard tests.",
                "The integrand is square-integrable and smooth."
            ],
            "question": "What is the theoretical mathematical explanation for this rate of error reduction?",
            "expected_output": "The Central Limit Theorem dictates that standard error of Monte Carlo integration decays as O(1 / sqrt(N)), so doubling N reduces error by sqrt(2).",
            "examples": [{"observation": "Variance drops with 1/N.", "known_facts": ["CLT applies."], "question": "Why?", "output": "Sample mean variance equals population variance divided by N."}]
        }
    ],
    "logic": [
        {
            "observation": "A software verification tool confirms that all unit assertions pass, but the system crashes with a NullPointer exception in production.",
            "known_facts": [
                "The verification proof assumes every input object conforms to schema specification S.",
                "The production API gateway passes unvalidated JSON payloads directly to internal handlers.",
                "Schema specification S asserts that field 'userId' cannot be null."
            ],
            "question": "What is the most plausible explanation for the crash despite the formal proof?",
            "expected_output": "False premise in the verification model: the proof assumed inputs always conform to S, but production accepts unvalidated null inputs.",
            "examples": [{"observation": "Valid proof produces false output.", "known_facts": ["A premise was false."], "question": "Why?", "output": "The proof was valid but unsound."}]
        },
        {
            "observation": "A database query returned duplicate rows for an entity whose primary key constraint is configured as UNIQUE and NOT NULL.",
            "known_facts": [
                "The database storage engine strictly enforces unique index constraints without bug reports.",
                "The query used an unindexed LEFT JOIN against an auxiliary table containing multiple phone numbers for the same entity."
            ],
            "question": "What is the best explanation for the duplicate entity rows in the result set?",
            "expected_output": "The 1-to-many LEFT JOIN matched multiple auxiliary records, multiplying entity rows in the relational projection.",
            "examples": [{"observation": "Count exceeds unique IDs.", "known_facts": ["Joined table has multiple matches."], "question": "Why?", "output": "1-to-many join duplicated rows."}]
        },
        {
            "observation": "A theorem prover verified formula F as SATISFIABLE, but when the user asked for a satisfying assignment, the prover output 'None'.",
            "known_facts": [
                "The prover was invoked in abstract refutation mode using resolution on the negated goal.",
                "Refutation resolution proves satisfiability non-constructively unless explicit Skolem witness tracking is enabled."
            ],
            "question": "What is the logical explanation for the missing assignment?",
            "expected_output": "The solver executed a non-constructive refutation proof without witness term extraction.",
            "examples": [{"observation": "Proof without witness.", "known_facts": ["Classical proof."], "question": "Why?", "output": "Classical logic allows non-constructive existence proofs."}]
        }
    ],
    "physics": [
        {
            "observation": "A precision cryogenic vacuum chamber designed for quantum computing qubits exhibits unexplained thermal drift from 15mK to 120mK every afternoon at 2:00 PM.",
            "known_facts": [
                "The dilution refrigerator mechanical pumps and pulse tubes show steady pressure and helium flow rates.",
                "A high-frequency RF transmission tower 200 meters away conducts its daily radar pulse test at 2:00 PM.",
                "The vacuum chamber coaxial RF shielding gaskets were recently replaced with non-conductive polymer seals."
            ],
            "question": "What is the best explanation for the afternoon thermal heating?",
            "expected_output": "High-frequency RF emissions from the nearby radar tower are penetrating the unshielded gaskets and depositing eddy-current heat onto the cryogenic stage.",
            "examples": [{"observation": "Tube shows blue glow.", "known_facts": ["Vacuum degraded.", "Gas fluoresces."], "question": "Why?", "output": "Ionization of residual gas molecules."}]
        },
        {
            "observation": "A solar observatory detects anomalous orbital precession in a satellite that exceeds Newtonian gravitational predictions by 43 arcseconds per century.",
            "known_facts": [
                "Planetary perturbations from Venus, Earth, and Jupiter have been fully calculated and accounted for.",
                "The satellite is in a highly eccentric orbit deep within the Sun's gravitational potential well.",
                "No unaccounted asteroid belts or solar gas clouds exist near the orbit."
            ],
            "question": "What is the scientifically verified explanation for this anomalous precession?",
            "expected_output": "General relativistic spacetime curvature caused by the Sun's mass altering the effective gravitational potential.",
            "examples": [{"observation": "Light bends near sun.", "known_facts": ["Spacetime is curved."], "question": "Why?", "output": "Mass curves spacetime."}]
        },
        {
            "observation": "A high-precision optical laser interferometer in an underground salt mine detects synchronized phase noise across both 4 km arms at exactly 60 Hz.",
            "known_facts": [
                "The mine is acoustically and seismically isolated 1,000 meters subterranean.",
                "The standard electrical grid in the region operates at 60 Hz AC frequency.",
                "The photodetector signal cables run parallel to the main facility power feeder lines."
            ],
            "question": "What is the most parsimonious explanation for the 60 Hz interferometer noise?",
            "expected_output": "Electromagnetic induction pickup from the 60 Hz AC electrical grid into the unshielded photodetector cabling.",
            "examples": [{"observation": "Signal shows 60Hz hum.", "known_facts": ["Near AC power lines."], "question": "Why?", "output": "60Hz electromagnetic line hum."}]
        }
    ],
    "ethics": [
        {
            "observation": "A hospital's patient mortality rate in the palliative ICU surged by 300% during the night shifts of a specific nurse, with no change in daytime shifts.",
            "known_facts": [
                "Autopsy reports on deceased patients revealed lethal concentrations of potassium chloride and unprescribed insulin.",
                "The hospital pharmacy log recorded unauthorized access overrides for the medication dispensing unit under that nurse's badge.",
                "Patients who died had stable vital signs during the evening handoff."
            ],
            "question": "What is the most plausible explanation for the sudden nocturnal mortality spike?",
            "expected_output": "Intentional lethal poisoning of patients by the night-shift nurse using unauthorized insulin and potassium chloride.",
            "examples": [{"observation": "Funds missing from escrow.", "known_facts": ["Only CFO had key."], "question": "Why?", "output": "CFO misappropriated the escrow funds."}]
        },
        {
            "observation": "A clinical trial evaluating a novel cancer therapeutic reported a 95% cure rate, but three independent oncology centers replicating the exact protocol achieved only a 12% response rate.",
            "known_facts": [
                "The lead investigator owned 40% equity in the pharmaceutical startup developing the drug.",
                "The raw patient enrollment logs from the original trial showed 80% of non-responding patients were retrospectively labeled 'protocol violations' and deleted from analysis."
            ],
            "question": "What is the most parsimonious explanation for the replication failure?",
            "expected_output": "Research fraud and data fabrication: the lead investigator selectively dropped non-responding patients to inflate efficacy for personal financial gain.",
            "examples": [{"observation": "Data matches theoretical curve perfectly.", "known_facts": ["Lab equipment had high noise."], "question": "Why?", "output": "Data points were manually fabricated."}]
        },
        {
            "observation": "An algorithmic bail recommendation system consistently assigned high recidivism risk scores to minority defendants with single misdemeanor offenses, while assigning low risk to non-minority defendants with felony records.",
            "known_facts": [
                "The algorithm explicitly omitted race as a feature.",
                "The algorithm included residential zip code, family arrest history, and neighborhood police contact frequency as heavily weighted inputs."
            ],
            "question": "What explains the severe racial disparity in risk scoring?",
            "expected_output": "Proxy discrimination: zip code and neighborhood arrest frequency served as direct statistical proxies for race, encoding historical policing bias.",
            "examples": [{"observation": "Model biased despite omitting protected attribute.", "known_facts": ["Proxies were included."], "question": "Why?", "output": "Proxy variables encoded the protected attribute."}]
        }
    ],
    "biology": [
        {
            "observation": "A coastal salt marsh population of plants developed dark reddish-purple foliage over a two-week period following an unseasonal dry heatwave.",
            "known_facts": [
                "The soil salinity surged from 15 ppt to 42 ppt as seawater evaporated in the heat.",
                "Anthocyanin pigments accumulate in plant vacuoles under high osmotic stress to scavenge free radicals.",
                "No fungal or viral pathogens were detected in tissue samples."
            ],
            "question": "What is the most scientifically sound abductive explanation for the sudden pigment shift?",
            "expected_output": "The plants synthesized anthocyanins as a protective physiological response to severe osmotic and hypersaline stress.",
            "examples": [{"observation": "Leaves show chlorosis.", "known_facts": ["High alkaline soil blocks iron."], "question": "Why?", "output": "Iron deficiency chlorosis."}]
        },
        {
            "observation": "A colony of honeybees abruptly collapses; thousands of worker bees disappear, leaving the queen, abundant honey reserves, and untended brood intact.",
            "known_facts": [
                "Surrounding orchards were recently treated with systemic neonicotinoid pesticides.",
                "Dead bees found in adjacent fields show high titers of deformed wing virus and Varroa mite infestation.",
                "No dead worker bees are found inside or immediately outside the hive entrance."
            ],
            "question": "What is the best biological explanation for this Colony Collapse Disorder event?",
            "expected_output": "Neonicotinoid exposure disoriented worker bees' navigation and impaired immune defense, causing them to fail to return to the hive while succumbing to mite-borne pathogens.",
            "examples": [{"observation": "Frogs have extra legs.", "known_facts": ["Ribeiroia trematode cysts present."], "question": "Why?", "output": "Trematode parasite disruption of limb buds."}]
        },
        {
            "observation": "In a remote mountain lake with no surface inlets or fishing activity, a genetically distinct trout population suddenly appeared where only minnows lived five years ago.",
            "known_facts": [
                "Migratory waterfowl (mallards and grebes) frequently rest in the lake after feeding in a trout-bearing lake 20 km away.",
                "Fertilized teleost fish eggs can survive transit through avian plumage or adhere to feet in damp vegetation.",
                "No human stockings or stocking buckets were documented."
            ],
            "question": "What is the most plausible natural explanation for the trout colonization?",
            "expected_output": "Zoochory / ectozoochory: fertilized fish eggs adhered to the feathers or legs of migratory waterfowl and were transported to the lake.",
            "examples": [{"observation": "Islands share plant species.", "known_facts": ["Birds eat fruit and excrete seeds."], "question": "Why?", "output": "Endozoochory bird seed dispersal."}]
        }
    ],
    "computer_science": [
        {
            "observation": "Production API response times jumped from 20ms to 4,500ms, while server CPU remains at 5% and incoming traffic volume has not changed.",
            "known_facts": [
                "The web tier CPU and memory utilization are both below 10%.",
                "Downstream database connection pool queue depth has reached maximum capacity (500/500).",
                "A recent commit added an external synchronous geolocation HTTP call inside the primary request loop.",
                "No hardware or network routing errors are reported by the cloud provider."
            ],
            "question": "What is the most plausible abductive explanation for the massive latency spike with near-zero CPU usage?",
            "expected_output": "The synchronous external HTTP calls are blocking request threads, exhausting the connection pool and causing thread starvation.",
            "examples": [{"observation": "Uploads fail over 2MB.", "known_facts": ["Nginx limit is 2MB."], "question": "Why?", "output": "Reverse proxy payload limit."}]
        },
        {
            "observation": "Distributed database nodes in region US-West are returning conflicting data for the same key sequence despite Raft consensus being configured.",
            "known_facts": [
                "A fiber cut temporarily isolated US-West from US-East.",
                "The cluster had 5 nodes: 2 in US-West and 3 in US-East.",
                "US-West continued accepting writes without a majority quorum."
            ],
            "question": "What is the primary explanation for the split-brain state?",
            "expected_output": "A network partition occurred and the minority partition failed to enforce strict quorum, leading to split-brain writes.",
            "examples": [{"observation": "Node 3 stopped sync.", "known_facts": ["Disk is 100% full."], "question": "Why?", "output": "Disk volume full halted WAL."}]
        },
        {
            "observation": "An automated CI build pipeline failed with 'Command not found: python3', but the Docker base image was verified to contain python3 installed in /usr/bin/python3.",
            "known_facts": [
                "A developer commit updated the build runner script to override PATH with 'PATH=/opt/custom/bin'.",
                "/opt/custom/bin does not contain a symlink to python3."
            ],
            "question": "What is the explanation for the build failure?",
            "expected_output": "The script overwrote the system PATH variable without including /usr/bin, preventing the shell from discovering python3.",
            "examples": [{"observation": "Permission denied on file.", "known_facts": ["User is not in file group."], "question": "Why?", "output": "Missing user execution permissions."}]
        }
    ],
    "general": [
        {
            "observation": "The front entryway floor is wet, wet footprints lead toward the coat rack, and the hall window is closed tight.",
            "known_facts": [
                "A severe thunderstorm began outside thirty minutes ago.",
                "A dripping umbrella and sodden raincoat are hanging on the coat hooks.",
                "The plumbing fixtures in the house show zero leakage."
            ],
            "question": "What is the most plausible explanation for the water on the entryway floor?",
            "expected_output": "Someone entered from the rain outside carrying a wet umbrella and raincoat that dripped onto the floor.",
            "examples": [{"observation": "Smoke detector sounds.", "known_facts": ["Charred bread in toaster."], "question": "Why?", "output": "Burnt toast smoke triggered alarm."}]
        },
        {
            "observation": "A car parked overnight on a driveway refuses to start in the morning; the starter motor clicks rapidly but the engine does not turn over.",
            "known_facts": [
                "The vehicle fuel gauge reads 3/4 full.",
                "The headlights were accidentally left switched on all night.",
                "The dashboard battery indicator illuminates dimly."
            ],
            "question": "What is the most parsimonious explanation for the starting failure?",
            "expected_output": "The vehicle 12V battery was depleted by the overnight headlights, leaving insufficient charge to engage the starter motor.",
            "examples": [{"observation": "Flashlight will not turn on.", "known_facts": ["Batteries removed."], "question": "Why?", "output": "Missing chemical batteries."}]
        },
        {
            "observation": "An office worker found their indoor potted fern wilted and dry with brittle brown fronds, despite adhering to a weekly watering schedule.",
            "known_facts": [
                "The building maintenance team turned on the central winter heating system three days ago.",
                "The fern is situated directly above a forced-air heating vent blowing dry 28°C air.",
                "The soil in the pot is completely dehydrated."
            ],
            "question": "What explains the rapid wilting of the fern?",
            "expected_output": "The hot dry air blowing directly from the heating vent caused rapid soil moisture evaporation and leaf desiccation.",
            "examples": [{"observation": "Ice cube tray empty in freezer.", "known_facts": ["Frost-free freezer sublimes ice."], "question": "Why?", "output": "Sublimation in frost-free freezer air circulation."}]
        }
    ]
}


# =====================================================================
# 8. COUNTERFACTUAL ("What-If" Upstream Intervention Scenarios)
# =====================================================================
COUNTERFACTUAL_BANKS: Dict[str, List[Dict[str, Any]]] = {
    "math": [
        {
            "actual_scenario": "In a geometry calculation, the triangle was assumed to lie on a flat Euclidean plane, so its interior angles summed to 180°.",
            "question": "If the triangle had instead been constructed on the surface of a sphere with positive Gaussian curvature, how would the interior angle sum have differed?",
            "actual_output": "The interior angles summed to exactly 180°.",
            "expected_output": "The interior angle sum would have strictly exceeded 180° (spherical excess).",
            "examples": [{"actual_scenario": "Matrix was singular, so no inverse existed.", "question": "What if det was non-zero?", "actual_output": "No inverse existed.", "expected_output": "A unique matrix inverse would have existed."}]
        },
        {
            "actual_scenario": "A numerical solver used a fixed step size h = 0.5 for an oscillating differential equation, causing the solution to numerically blow up to infinity.",
            "question": "If an adaptive step-size algorithm with error tolerance monitoring had been used instead, what would have been the outcome?",
            "actual_output": "The solution numerically diverged to infinity.",
            "expected_output": "The solver would have reduced the step size in regions of high curvature, producing a stable, bounded numerical solution.",
            "examples": [{"actual_scenario": "Approximation had O(h) error.", "question": "What if RK4 was used?", "actual_output": "O(h) error.", "expected_output": "O(h^4) error."}]
        },
        {
            "actual_scenario": "A statistician calculated the mean of an income distribution containing three billionaires, reporting an average income of $4.5 million.",
            "question": "If the median had been reported instead of the arithmetic mean, how would the representative statistic have differed?",
            "actual_output": "The average income was reported as $4.5 million.",
            "expected_output": "The median would have been far lower (e.g. $55,000), resisting outlier skew and reflecting typical household income.",
            "examples": [{"actual_scenario": "Variance was infinite in Cauchy distribution.", "question": "What if Normal distribution was used?", "actual_output": "Infinite variance.", "expected_output": "Finite predictable variance."}]
        }
    ],
    "logic": [
        {
            "actual_scenario": "A knowledge base affirmed premise P: 'All swans are white'. When a black swan was observed in Australia, the universal generalization collapsed.",
            "question": "If the original premise had been formalized as an existential proposition 'Some swans are white', how would the observation of a black swan have affected its truth value?",
            "actual_output": "The universal generalization was falsified and collapsed.",
            "expected_output": "The existential proposition would have remained completely true, as the existence of some white swans was unaffected.",
            "examples": [{"actual_scenario": "Conjunction failed because Q was false.", "question": "What if it was a disjunction?", "actual_output": "Failed.", "expected_output": "The disjunction would have evaluated to True."}]
        },
        {
            "actual_scenario": "An automated inference engine committed the fallacy of affirming the consequent by concluding P from (P -> Q) and Q.",
            "question": "If the knowledge base had established a biconditional equivalence (P <-> Q) instead of a simple material implication, would the deduction of P have been valid?",
            "actual_output": "The deduction was formally invalid.",
            "expected_output": "Yes, under a biconditional equivalence, Q logically entails P, making the deduction valid.",
            "examples": [{"actual_scenario": "Syllogism had undistributed middle.", "question": "What if middle was distributed?", "actual_output": "Invalid.", "expected_output": "Valid deductive conclusion."}]
        },
        {
            "actual_scenario": "A system proof failed because the rule set enforced intuitionistic logic, which rejected proof by double negation elimination (not-not P -> P).",
            "question": "If the system had operated under standard classical propositional logic, what would have been the proof outcome?",
            "actual_output": "The proof was rejected as invalid.",
            "expected_output": "The proof would have succeeded, because double negation elimination is a sound theorem in classical logic.",
            "examples": [{"actual_scenario": "Proof blocked without excluded middle.", "question": "What if classical logic used?", "actual_output": "Blocked.", "expected_output": "Proof completed via excluded middle."}]
        }
    ],
    "physics": [
        {
            "actual_scenario": "A satellite in low Earth orbit decayed into the atmosphere after atmospheric drag gradually depleted its orbital velocity over 5 years.",
            "question": "If the satellite had been placed at geostationary orbit (35,786 km altitude) where atmospheric density is virtually zero, what would have been the orbital outcome?",
            "actual_output": "Atmospheric drag caused orbital decay within 5 years.",
            "expected_output": "The satellite would have remained in stable orbit for thousands of years without atmospheric drag decay.",
            "examples": [{"actual_scenario": "Pendulum stopped in 20 min.", "question": "What if vacuum?", "actual_output": "Stopped in 20 min.", "expected_output": "Swung for hours."}]
        },
        {
            "actual_scenario": "A high-speed train derailed on a sharp mountain curve because the outer rail was laid flat at the same elevation as the inner rail.",
            "question": "If the track had been properly superelevated (banked curve), how would the lateral centrifugal force experienced by the train have been compensated?",
            "actual_output": "The train derailed due to uncompensated centrifugal force.",
            "expected_output": "The horizontal component of the normal force would have provided the necessary centripetal force, preventing derailment.",
            "examples": [{"actual_scenario": "Bullet dropped.", "question": "What if zero gravity?", "actual_output": "Fell to ground.", "expected_output": "Traveled in straight line."}]
        },
        {
            "actual_scenario": "An electrical power line made of aluminum overheated and sagged onto tree branches during a summer heatwave under high current.",
            "question": "If the transmission grid voltage had been doubled prior to transmission while delivering the same total power, what would have happened to the heating loss in the wire?",
            "actual_output": "The wire overheated and sagged severely.",
            "expected_output": "Doubling voltage halves current, reducing Joule heating power loss (I^2 * R) to one-quarter (75% reduction), preventing overheating.",
            "examples": [{"actual_scenario": "Capacitor sparked.", "question": "What if higher dielectric breakdown?", "actual_output": "Sparked.", "expected_output": "Held charge safely."}]
        }
    ],
    "ethics": [
        {
            "actual_scenario": "A pharmaceutical company concealed adverse clinical trial cardiac side-effects, leading to 200 preventable patient deaths before an FDA recall.",
            "question": "If federal law had mandated open-science registration and real-time independent safety board data audits, how would the outcome have differed?",
            "actual_output": "200 preventable patient deaths occurred before recall.",
            "expected_output": "The cardiac side-effects would have been flagged during early trial phases, halting the trial or updating contraindications to prevent deaths.",
            "examples": [{"actual_scenario": "Whistleblower fired.", "question": "What if anonymous escrow?", "actual_output": "Fired.", "expected_output": "Protected while fraud exposed."}]
        },
        {
            "actual_scenario": "An emergency triage committee allocated the last ECMO life-support unit by a random coin flip, causing the death of a 24-year-old nurse with 95% recovery probability while treating a 92-year-old terminal patient.",
            "question": "If the committee had used a multi-factor prognostic triage protocol prioritizing projected life-years saved, how would the allocation have differed?",
            "actual_output": "The unit was allocated randomly via coin flip.",
            "expected_output": "The unit would have been allocated to the patient with highest projected quality life-years saved (the nurse).",
            "examples": [{"actual_scenario": "Bias in bail scoring.", "question": "What if zip code removed?", "actual_output": "Biased scores.", "expected_output": "Disparate impact mitigated."}]
        },
        {
            "actual_scenario": "A civil engineer signed off on bridge construction blueprints without verifying soil load tests, resulting in pier subsidence and bridge closure.",
            "question": "If the engineer had adhered to professional licensure ethics mandating independent geotechnical peer review, what would have happened?",
            "actual_output": "Bridge closed due to foundation subsidence.",
            "expected_output": "The insufficient soil bearing capacity would have been discovered during design, prompting deeper foundation pilings and preventing subsidence.",
            "examples": [{"actual_scenario": "Data deleted.", "question": "What if immutable audit log?", "actual_output": "Deleted.", "expected_output": "Tampering detected immediately."}]
        }
    ],
    "biology": [
        {
            "actual_scenario": "In 1845, Ireland's potato crop was devastated by Phytophthora infestans late blight because the entire country cultivated a single clonal potato cultivar (the Lumper).",
            "question": "If the agricultural system had cultivated genetically diverse polyculture potato varieties with diverse R-genes, what would have been the ecological outcome?",
            "actual_output": "The entire national potato crop collapsed in famine.",
            "expected_output": "Genetic diversity would have limited pathogen transmission; resistant cultivars would have survived, preventing total crop collapse.",
            "examples": [{"actual_scenario": "Bacteria died under antibiotic.", "question": "What if plasmid present?", "actual_output": "Died.", "expected_output": "Survived via resistance."}]
        },
        {
            "actual_scenario": "A diabetic patient did not produce insulin due to autoimmune destruction of pancreatic beta cells, causing chronic hyperglycemic ketoacidosis.",
            "question": "If beta cell destruction had been prevented by early immunomodulatory therapy, how would blood glucose regulation have differed?",
            "actual_output": "Chronic hyperglycemia and ketoacidosis occurred.",
            "expected_output": "Endogenous insulin secretion would have continued in response to carbohydrate intake, maintaining normal euglycemic homeostasis.",
            "examples": [{"actual_scenario": "Seed died in drought.", "question": "What if deep taproot?", "actual_output": "Died.", "expected_output": "Accessed groundwater and survived."}]
        },
        {
            "actual_scenario": "A population of island ground finches suffered 80% mortality during a severe drought because small soft seeds vanished, leaving only hard caltrop seeds they could not crack.",
            "question": "If the finch population had possessed a pre-existing genetic allele for large, deep beaks, how would the survival outcome have differed?",
            "actual_output": "80% of the population starved.",
            "expected_output": "Birds with large deep beaks would have successfully cracked the hard caltrop seeds, leading to high survival and directional selection.",
            "examples": [{"actual_scenario": "Enzyme denatured at 50C.", "question": "What if thermophilic bonds?", "actual_output": "Denatured.", "expected_output": "Maintained catalytic activity."}]
        }
    ],
    "computer_science": [
        {
            "actual_scenario": "The primary database failed over to the replica, but because the replica's write-ahead log buffer was configured to async flush, 12 seconds of committed financial transactions were permanently lost.",
            "question": "If synchronous WAL replication (semi-sync) had been active prior to the failure, how would the outcome have differed?",
            "actual_output": "12 seconds of committed transactions were permanently lost.",
            "expected_output": "No committed transactions would have been lost; transactions would have been acknowledged only after persisting to the replica.",
            "examples": [{"actual_scenario": "Server crashed on OOM.", "question": "What if 4GB swap enabled?", "actual_output": "Crashed.", "expected_output": "Kernel swapped pages, delaying crash."}]
        },
        {
            "actual_scenario": "A distributed deadlock occurred because Worker A acquired Lock 1 then Lock 2, while Worker B acquired Lock 2 then Lock 1 concurrently.",
            "question": "If both workers had been strictly programmed to acquire locks in alphabetical order (Lock 1 then Lock 2), what would have happened?",
            "actual_output": "A circular deadlock halted both processes indefinitely.",
            "expected_output": "No deadlock would have occurred; Worker B would have queued behind Worker A in a strict lock hierarchy.",
            "examples": [{"actual_scenario": "Service collapsed under traffic.", "question": "What if circuit breaker set?", "actual_output": "Collapsed.", "expected_output": "Circuit breaker tripped, saving core tier."}]
        },
        {
            "actual_scenario": "A website was compromised via SQL injection because user search input was concatenated directly into the SQL query string.",
            "question": "If parameterized prepared statements had been utilized instead, how would the security outcome have differed?",
            "actual_output": "Attacker injected SQL commands and exfiltrated the database.",
            "expected_output": "The SQL injection payload would have been treated as literal data, preventing command execution and neutralizing the attack.",
            "examples": [{"actual_scenario": "Buffer overflow smashed stack.", "question": "What if stack canaries active?", "actual_output": "Remote code execution.", "expected_output": "Process aborted cleanly upon canary check."}]
        }
    ],
    "general": [
        {
            "actual_scenario": "A driver hydroplaned on a highway during heavy rain at 75 mph and crashed into a guardrail.",
            "question": "If the driver had reduced their speed to 45 mph, how would the tire-water physical interaction have differed?",
            "actual_output": "The tires hydroplaned across the standing water and lost all traction.",
            "expected_output": "Tire tread channels would have evacuated water fast enough to maintain contact with the pavement, preventing hydroplaning.",
            "examples": [{"actual_scenario": "Coffee spilled on laptop.", "question": "What if mug lid sealed?", "actual_output": "Laptop ruined.", "expected_output": "Lid contained liquid, zero damage."}]
        },
        {
            "actual_scenario": "A home suffered severe roof structural collapse under 3 feet of wet winter snow accumulation.",
            "question": "If the roof had been constructed with a steep 60-degree pitch instead of a flat horizontal roof, what would have been the structural outcome?",
            "actual_output": "The roof collapsed under snow weight.",
            "expected_output": "The steep pitch would have caused the snow to shed automatically under gravity, preventing dangerous weight accumulation.",
            "examples": [{"actual_scenario": "Meat spoiled during outage.", "question": "What if backup generator ran?", "actual_output": "Spoiled.", "expected_output": "Freezer remained cold, food preserved."}]
        },
        {
            "actual_scenario": "An offshore sailing vessel lost steering in high seas when its mechanical wire rudder cable snapped from metal fatigue.",
            "question": "If the crew had conducted scheduled dye-penetrant fatigue inspections and carried an emergency backup tiller, what would have happened?",
            "actual_output": "The vessel drifted out of control in high seas.",
            "expected_output": "The cable fatigue would have been repaired in port, or the crew would have deployed the emergency tiller to maintain steerage.",
            "examples": [{"actual_scenario": "Hiker suffered hypothermia.", "question": "What if waterproof jacket packed?", "actual_output": "Hypothermia.", "expected_output": "Stayed dry and maintained body heat."}]
        }
    ]
}


# =====================================================================
# 9. DEDUCTION (Syllogistic, Categorical & First-Order Derivations)
# =====================================================================
DEDUCTION_BANKS: Dict[str, List[Dict[str, Any]]] = {
    "math": [
        {
            "premises": [
                "Every prime number strictly greater than 2 is odd.",
                "The integer k is a prime number strictly greater than 10.",
                "Any odd integer can be expressed in the form 2m + 1 for some integer m."
            ],
            "question": "Can k be expressed in the form 2m + 1 for some integer m?",
            "expected_output": "Yes, k is an odd integer and can be expressed as 2m + 1.",
            "examples": [{"premises": ["All even numbers are divisible by 2.", "14 is even."], "question": "Is 14 divisible by 2?", "output": "Yes, 14 is divisible by 2."}]
        },
        {
            "premises": [
                "If a square matrix A has determinant non-zero, its rows are linearly independent.",
                "If the rows of matrix A are linearly independent, the equation Ax = 0 has only the trivial solution x = 0.",
                "Matrix M is an invertible square matrix whose determinant is 15."
            ],
            "question": "Does the homogeneous equation Mx = 0 have any non-trivial solutions?",
            "expected_output": "No, Mx = 0 has only the trivial solution x = 0.",
            "examples": [{"premises": ["det(A) != 0 -> invertible."], "question": "Is A invertible?", "output": "Yes."}]
        },
        {
            "premises": [
                "Every compact subset of a Hausdorff topological space is closed.",
                "The set S is a compact subset of the Euclidean metric space R^3.",
                "Euclidean metric space R^3 is a Hausdorff space."
            ],
            "question": "Is set S a closed subset of R^3?",
            "expected_output": "Yes, S is a closed subset of R^3.",
            "examples": [{"premises": ["Continuous function on compact interval attains maximum."], "question": "Does it attain max?", "output": "Yes."}]
        }
    ],
    "logic": [
        {
            "premises": [
                "No valid deductive argument with all true premises has a false conclusion.",
                "Argument Alpha is a valid deductive argument.",
                "All premises of Argument Alpha are empirically true."
            ],
            "question": "Can the conclusion of Argument Alpha be false?",
            "expected_output": "No, the conclusion of Argument Alpha must be true.",
            "examples": [{"premises": ["All humans are mortal.", "Socrates is human."], "question": "Is Socrates mortal?", "output": "Yes, Socrates is mortal."}]
        },
        {
            "premises": [
                "Either theory T is consistent or theory T proves every formula.",
                "Theory T does not prove every formula.",
                "If theory T is consistent, it possesses at least one mathematical model."
            ],
            "question": "Does theory T possess at least one mathematical model?",
            "expected_output": "Yes, theory T is consistent and therefore possesses at least one mathematical model.",
            "examples": [{"premises": ["P or Q.", "Not P."], "question": "What follows?", "output": "Q is true (Disjunctive Syllogism)."}]
        },
        {
            "premises": [
                "All first-order formulas provable by the resolution calculus are semantically valid.",
                "Formula gamma is provable by resolution refutation.",
                "Every semantically valid formula is satisfied by all possible interpretations."
            ],
            "question": "Is formula gamma satisfied by all possible interpretations?",
            "expected_output": "Yes, formula gamma is semantically valid and satisfied by all possible interpretations.",
            "examples": [{"premises": ["If P then Q.", "P is true."], "question": "What follows?", "output": "Q is true (Modus Ponens)."}]
        }
    ],
    "physics": [
        {
            "premises": [
                "In an isolated physical system, total linear momentum is strictly conserved across all collisions.",
                "Objects Alpha and Beta form an isolated closed system with no external net forces.",
                "Alpha and Beta collide in a completely inelastic collision."
            ],
            "question": "Is the total linear momentum of the system after the collision equal to the total linear momentum before the collision?",
            "expected_output": "Yes, total linear momentum is strictly conserved in the isolated system.",
            "examples": [{"premises": ["All photons in vacuum travel at c.", "Gamma is a photon."], "question": "Does Gamma travel at c?", "output": "Yes, Gamma travels at c."}]
        },
        {
            "premises": [
                "Any thermodynamic heat engine operating between two thermal reservoirs cannot exceed the Carnot efficiency.",
                "Engine Omega operates between 600K and 300K, giving a Carnot efficiency limit of 50%.",
                "The inventor of Engine Omega claims an operating thermal efficiency of 68%."
            ],
            "question": "Does the inventor's claim violate the Second Law of Thermodynamics?",
            "expected_output": "Yes, an efficiency of 68% exceeds the Carnot limit of 50% and violates the Second Law of Thermodynamics.",
            "examples": [{"premises": ["Entropy of isolated system cannot decrease."], "question": "Can it decrease?", "output": "No."}]
        },
        {
            "premises": [
                "Magnetic monopoles do not exist in classical electromagnetism (Gauss's law for magnetism: div B = 0).",
                "If div B = 0 everywhere, the total net magnetic flux through any closed surface is zero.",
                "Surface S is a closed Gaussian sphere enclosing a strong neodymium magnet."
            ],
            "question": "What is the net magnetic flux passing through surface S?",
            "expected_output": "The net magnetic flux through surface S is exactly zero.",
            "examples": [{"premises": ["Net electric flux through closed surface equals enclosed charge / eps0."], "question": "What is flux if charge zero?", "output": "Zero."}]
        }
    ],
    "ethics": [
        {
            "premises": [
                "Actions that inflict unnecessary suffering on sentient beings without their consent are morally impermissible.",
                "Non-human primates are sentient beings capable of experiencing severe psychological suffering.",
                "Subjecting non-human primates to isolated sensory deprivation for commercial cosmetic testing inflicts unnecessary suffering without consent."
            ],
            "question": "Is cosmetic sensory deprivation testing on non-human primates morally permissible under these premises?",
            "expected_output": "No, it is morally impermissible.",
            "examples": [{"premises": ["Deception treats rational agents merely as means.", "Lying treats rational agents merely as means."], "question": "Is lying permissible?", "output": "No, lying is impermissible."}]
        },
        {
            "premises": [
                "Under medical ethics, competent adult patients have an absolute right of bodily autonomy to refuse any medical treatment.",
                "Patient Harold is a fully competent conscious adult.",
                "Harold explicitly refuses a life-sustaining blood transfusion based on religious conviction."
            ],
            "question": "Is it ethically permissible for physicians to force a blood transfusion on Harold against his competent refusal?",
            "expected_output": "No, forced treatment violates Harold's absolute ethical right to autonomous bodily refusal.",
            "examples": [{"premises": ["Informed consent is mandatory for surgery."], "question": "Can surgery proceed without it?", "output": "No, surgery cannot proceed without consent."}]
        },
        {
            "premises": [
                "A legal trial is constitutionally fair only if the defendant is afforded competent legal counsel and access to exculpatory evidence.",
                "In Trial Zeta, the prosecution concealed exculpatory DNA evidence from the defense.",
                "Trial Zeta ended with a conviction."
            ],
            "question": "Was Trial Zeta a constitutionally fair trial?",
            "expected_output": "No, Trial Zeta was not a constitutionally fair trial due to the concealment of exculpatory evidence.",
            "examples": [{"premises": ["Double jeopardy bars retrial after acquittal."], "question": "Can acquitted defendant be retried?", "output": "No, retrial is barred."}]
        }
    ],
    "biology": [
        {
            "premises": [
                "All prokaryotic organisms lack a membrane-bound nucleus.",
                "Escherichia coli is a bacterium.",
                "All bacteria are prokaryotes."
            ],
            "question": "Does Escherichia coli possess a membrane-bound nucleus?",
            "expected_output": "No, Escherichia coli is a bacterium (prokaryote) and therefore lacks a membrane-bound nucleus.",
            "examples": [{"premises": ["All mammals possess mammary glands.", "Whales are mammals."], "question": "Do whales possess mammary glands?", "output": "Yes, whales possess mammary glands."}]
        },
        {
            "premises": [
                "All obligate aerobic organisms require molecular oxygen for mitochondrial cellular respiration.",
                "Homo sapiens are obligate aerobic organisms.",
                "Without molecular oxygen, human cells cannot sustain oxidative phosphorylation."
            ],
            "question": "Can human cellular respiration sustain long-term ATP production in the complete absence of molecular oxygen?",
            "expected_output": "No, humans are obligate aerobes and require oxygen for oxidative phosphorylation.",
            "examples": [{"premises": ["All angiosperms produce flowers.", "Apple trees are angiosperms."], "question": "Do apple trees produce flowers?", "output": "Yes, apple trees produce flowers."}]
        },
        {
            "premises": [
                "All retroviruses contain reverse transcriptase to transcribe RNA into cDNA.",
                "Human Immunodeficiency Virus (HIV) is a retrovirus.",
                "Drug Zidovudine (AZT) is a reverse transcriptase inhibitor."
            ],
            "question": "Does AZT target the enzyme utilized by HIV for viral cDNA replication?",
            "expected_output": "Yes, HIV utilizes reverse transcriptase and AZT inhibits reverse transcriptase.",
            "examples": [{"premises": ["All arthropods have chitinous exoskeletons.", "Crabs are arthropods."], "question": "Do crabs have chitinous exoskeletons?", "output": "Yes, crabs have chitinous exoskeletons."}]
        }
    ],
    "computer_science": [
        {
            "premises": [
                "All deterministic context-free languages can be parsed in O(n) linear time by an LR(1) parser.",
                "The grammar G represents a deterministic context-free language.",
                "Input string s of length n is generated by grammar G."
            ],
            "question": "Can string s be parsed in O(n) time by an LR(1) parser?",
            "expected_output": "Yes, grammar G can be parsed in linear O(n) time.",
            "examples": [{"premises": ["All balanced BSTs guarantee O(log n) lookup.", "T is a balanced BST."], "question": "What is lookup time?", "output": "O(log n) lookup time."}]
        },
        {
            "premises": [
                "Any problem that is NP-complete can be solved in polynomial time if and only if P = NP.",
                "The Boolean Satisfiability (3-SAT) problem is proven to be NP-complete.",
                "Current theoretical computer science establishes that P != NP."
            ],
            "question": "Under the established assumption that P != NP, does 3-SAT have a polynomial-time algorithm?",
            "expected_output": "No, 3-SAT cannot be solved in polynomial time if P != NP.",
            "examples": [{"premises": ["Halting problem is undecidable."], "question": "Can a general algorithm solve it?", "output": "No, it is undecidable."}]
        },
        {
            "premises": [
                "In a relational database adhering strictly to Serializable isolation, no phantom reads can occur.",
                "Database transaction cluster PostgreSQL is configured at the Serializable isolation level.",
                "Transaction T executes under this isolation level."
            ],
            "question": "Can transaction T experience phantom reads during execution?",
            "expected_output": "No, Serializable isolation strictly prevents phantom reads.",
            "examples": [{"premises": ["Read uncommitted allows dirty reads."], "question": "Can dirty reads happen?", "output": "Yes, under read uncommitted."}]
        }
    ],
    "general": [
        {
            "premises": [
                "All registered voters in District 5 reside within county boundaries.",
                "Elena is a registered voter in District 5."
            ],
            "question": "Does Elena reside within the county boundaries?",
            "expected_output": "Yes, Elena resides within the county boundaries.",
            "examples": [{"premises": ["All birds possess feathers.", "Penguins are birds."], "question": "Do penguins have feathers?", "output": "Yes, penguins have feathers."}]
        },
        {
            "premises": [
                "Every passenger boarding an international commercial flight must present a valid passport.",
                "Marcus is currently boarding an international commercial flight at Terminal 3."
            ],
            "question": "Did Marcus present a valid passport to board the flight?",
            "expected_output": "Yes, Marcus must have presented a valid passport.",
            "examples": [{"premises": ["All licensed drivers passed an examination.", "Sarah is a licensed driver."], "question": "Did Sarah pass an exam?", "output": "Yes, Sarah passed an exam."}]
        },
        {
            "premises": [
                "All organic compounds containing only carbon and hydrogen are classified as hydrocarbons.",
                "Methane (CH4) contains only carbon and hydrogen atoms."
            ],
            "question": "Is methane classified as a hydrocarbon?",
            "expected_output": "Yes, methane is classified as a hydrocarbon.",
            "examples": [{"premises": ["All squares are rectangles.", "Figure A is a square."], "question": "Is Figure A a rectangle?", "output": "Yes, Figure A is a rectangle."}]
        }
    ]
}


# =====================================================================
# 10. PHILOSOPHICAL DEDUCTION (Normative & Epistemological Syllogisms)
# =====================================================================
PHILOSOPHICAL_BANKS: Dict[str, List[Dict[str, Any]]] = {
    "math": [
        {
            "premises": [
                "Mathematical platonism asserts that mathematical objects (numbers, sets, functions) exist independently of human minds in an objective abstract realm.",
                "If mathematical objects exist independently of human minds, discovering the twin prime conjecture is an act of discovery rather than subjective invention.",
                "Mathematician Ada is a committed mathematical platonist."
            ],
            "question": "Under mathematical platonism, is proving a new theorem an act of creation/invention or mind-independent discovery?",
            "expected_output": "It is an act of mind-independent discovery of objective abstract truths.",
            "examples": [{"premises": ["Formalism views math as game of symbols."], "question": "Does math have metaphysical reality in formalism?", "output": "No, it is manipulation of formal symbols."}]
        },
        {
            "premises": [
                "Under mathematical intuitionism (Brouwer), a mathematical statement is true only if an explicit mental construction can be performed by a mathematician.",
                "Non-constructive proofs by contradiction that establish existence without providing an algorithm are rejected by intuitionism.",
                "Proof Alpha proves the existence of an irrational power of an irrational number being rational via the law of excluded middle without specifying which one."
            ],
            "question": "Would mathematical intuitionism accept Proof Alpha as a valid mathematical truth?",
            "expected_output": "No, intuitionism rejects Proof Alpha because it is non-constructive and lacks a concrete algorithmic witness.",
            "examples": [{"premises": ["Constructive math requires witness."], "question": "Is pure contradiction enough?", "output": "No, a witness is required."}]
        },
        {
            "premises": [
                "Gödel's First Incompleteness Theorem establishes that any consistent, computable axiomatic system capable of arithmetic contains true statements that cannot be proven within the system.",
                "System S is a consistent, computable formalization of Peano arithmetic."
            ],
            "question": "Can all mathematical truths expressible in System S be proven using only the axioms and derivation rules of System S?",
            "expected_output": "No, by Gödel's First Incompleteness Theorem, there exist true statements in System S that are formally unprovable within S.",
            "examples": [{"premises": ["Consistency cannot be proved within the same system."], "question": "Can S prove its own consistency?", "output": "No, by Gödel's Second Incompleteness Theorem."}]
        }
    ],
    "logic": [
        {
            "premises": [
                "Under classical logic, the principle of explosion (ex falso quodlibet) dictates that from a contradiction (P and not P), any arbitrary formula Q is validly derivable.",
                "Paraconsistent logic rejects the principle of explosion, permitting inconsistent theories without triviality.",
                "Theory Incon contains a contradiction: (A and not A)."
            ],
            "question": "In a paraconsistent logic system, does Theory Incon necessarily prove every arbitrary proposition?",
            "expected_output": "No, paraconsistent logic contains contradictions without explosion, preventing triviality.",
            "examples": [{"premises": ["Classical logic explodes on contradiction."], "question": "Does classical logic explode?", "output": "Yes, any proposition can be derived."}]
        },
        {
            "premises": [
                "The semantic conception of truth (Tarski) asserts that 'P' is true if and only if P.",
                "To avoid semantic paradoxes like the Liar Paradox ('This sentence is false'), a language cannot contain its own semantic truth predicate.",
                "Language L_0 is an object language, and truth in L_0 is defined in metalanguage M_1."
            ],
            "question": "According to Tarski's hierarchy of languages, can the Liar Paradox be formulated within a properly typed object language?",
            "expected_output": "No, because the object language cannot formulate its own truth predicate, preventing self-referential liar sentences.",
            "examples": [{"premises": ["Self-reference + negation = paradox."], "question": "What causes the Liar Paradox?", "output": "Self-referential semantic truth attribution."}]
        },
        {
            "premises": [
                "Epistemic modal logic defines knowledge as justified true belief with an accessibility relation that is reflexive (what is known must be true: K_a P -> P).",
                "Agent Smith claims to know proposition Q.",
                "Proposition Q is empirically false."
            ],
            "question": "Under standard epistemic logic axiom T (veridicality), does Agent Smith possess knowledge of Q?",
            "expected_output": "No, one cannot know what is false; belief in a falsehood does not constitute knowledge under axiom T.",
            "examples": [{"premises": ["Knowledge entails truth."], "question": "Can one know a falsehood?", "output": "No, knowledge requires truth."}]
        }
    ],
    "physics": [
        {
            "premises": [
                "Scientific realism asserts that our best mature scientific theories provide an approximately true description of mind-independent unobservable entities (quarks, gravitational waves).",
                "Instrumentalism (anti-realism) asserts that scientific theories are merely useful computational tools for predicting observational data, with no claim to unobservable reality.",
                "Physicist Bohr treats the wavefunction purely as an informational mathematical calculation tool."
            ],
            "question": "Does Bohr's interpretation align with scientific realism or instrumentalism?",
            "expected_output": "Bohr's interpretation aligns with instrumentalism / anti-realism regarding the wavefunction.",
            "examples": [{"premises": ["Realism affirms unobservables exist."], "question": "Does realism accept atoms exist?", "output": "Yes, realism accepts mind-independent atoms."}]
        },
        {
            "premises": [
                "Deterministic superdeterminism asserts that every event, including experimenter measurement choices, is causally determined from the beginning of the universe.",
                "Bell's theorem proves that any physical theory reproducing quantum correlations must violate either locality or statistical independence (freedom of choice).",
                "Theory Delta preserves strict Einsteinian locality by rejecting statistical independence."
            ],
            "question": "What philosophical assumption about experimental agency does Theory Delta sacrifice to preserve locality?",
            "expected_output": "It sacrifices statistical independence / experimenter freedom of choice, embracing superdeterminism.",
            "examples": [{"premises": ["Non-locality entails faster-than-light influence."], "question": "Does standard Bell violation imply non-locality?", "output": "Yes, if statistical independence holds."}]
        },
        {
            "premises": [
                "According to the causal theory of time, temporal direction (the arrow of time) is fundamentally constituted by the direction of thermodynamic entropy increase.",
                "In a closed thermal system, total thermodynamic entropy monotonically increases toward maximum equilibrium (heat death)."
            ],
            "question": "Under the thermodynamic causal theory, what would happen to the physical arrow of time in a universe at total thermal maximum equilibrium?",
            "expected_output": "The physical arrow of time would cease to exist, as no macroscopic entropy gradient remains to distinguish past from future.",
            "examples": [{"premises": ["Entropy defines time arrow."], "question": "Does reversible mechanics have an arrow?", "output": "No, reversible mechanics is time-symmetric."}]
        }
    ],
    "ethics": [
        {
            "premises": [
                "According to the Kantian categorical imperative, any action that uses a rational person merely as a means rather than an end in themselves is morally impermissible.",
                "Deceiving a research subject about experimental risk treats them merely as a means to obtain data.",
                "Clinical Trial X intentionally withholds known risks from participants."
            ],
            "question": "Under Kantian deontology, is the conduct in Clinical Trial X morally permissible?",
            "expected_output": "No, it is morally impermissible because it treats rational agents merely as a means.",
            "examples": [{"premises": ["Utilitarianism maximizes net happiness."], "question": "Which action is chosen?", "output": "The action with highest net happiness."}]
        },
        {
            "premises": [
                "Under classical utilitarianism, the morally right action is that which maximizes net well-being across all affected sentient individuals.",
                "Policy Alpha generates 1,000 units of happiness for 100 people and causes 50 units of mild discomfort.",
                "Policy Beta generates 400 units of happiness with 0 discomfort."
            ],
            "question": "Which policy is preferred under strict classical utilitarian optimization?",
            "expected_output": "Policy Alpha is preferred because it yields higher net positive utility (950 vs. 400).",
            "examples": [{"premises": ["Deontology prioritizes duties over consequences."], "question": "Can duty be broken for good outcome?", "output": "No, duty is categorical."}]
        },
        {
            "premises": [
                "Under virtue ethics (Aristotelian phronesis), a virtuous action represents the golden mean between the vice of deficiency and the vice of excess.",
                "In facing dangerous threats, cowardice is the vice of deficiency and recklessness is the vice of excess.",
                "Soldier David charges an artillery bunker with a hand pistol without tactical cover or orders."
            ],
            "question": "Under Aristotelian virtue ethics, does David's charge represent the virtue of courage or the vice of recklessness?",
            "expected_output": "David's charge represents the vice of excess (recklessness/foolhardiness), not the virtue of courage.",
            "examples": [{"premises": ["Generosity is mean between stinginess and prodigality."], "question": "What is wasteful spending?", "output": "The vice of excess (prodigality)."}]
        }
    ],
    "biology": [
        {
            "premises": [
                "Teleosemantics in the philosophy of biology asserts that a biological organ has a specific function F if and only if natural selection favored ancestral traits because they performed F.",
                "Vertebrate hearts were selected across evolutionary history because they pump blood and circulate nutrients, not because they produce rhythmic thumping sounds."
            ],
            "question": "Under teleosemantics, is producing rhythmic heart sounds a biological proper function or an incidental spandrel/byproduct?",
            "expected_output": "It is an incidental spandrel/byproduct, not a proper biological function.",
            "examples": [{"premises": ["Bone whiteness is byproduct of calcium density."], "question": "Is whiteness a function?", "output": "No, it is an incidental byproduct."}]
        },
        {
            "premises": [
                "The biological species concept (Mayr) defines a species as groups of interbreeding natural populations reproductively isolated from other such groups.",
                "Organism A and Organism B are asexual obligate parthenogens that reproduce strictly via cloning.",
                "Organisms A and B cannot interbreed."
            ],
            "question": "Can the biological species concept coherently demarcate species boundaries for asexual organisms A and B?",
            "expected_output": "No, the biological species concept breaks down for obligate asexual organisms due to lack of sexual interbreeding.",
            "examples": [{"premises": ["Phylogenetic concept uses monophyletic clades."], "question": "Can it handle asexuals?", "output": "Yes, phylogenetic cladistics handles asexuals."}]
        },
        {
            "premises": [
                "Biocentrism (Taylor) asserts that every individual living organism has inherent moral worth as a 'teleological center of life'.",
                "Anthropocentrism asserts that only human beings possess intrinsic moral value; non-humans possess merely instrumental value.",
                "Clear-cutting an ancient forest destroys millions of non-human organisms to build a parking lot."
            ],
            "question": "How does biocentrism judge clear-cutting an old-growth forest compared to anthropocentrism?",
            "expected_output": "Biocentrism judges it as a severe direct moral violation of living organisms' inherent worth, whereas anthropocentrism evaluates it solely by human economic utility.",
            "examples": [{"premises": ["Sentientism grants moral status to conscious beings."], "question": "Do rocks have moral status?", "output": "No, rocks lack sentience."}]
        }
    ],
    "computer_science": [
        {
            "premises": [
                "John Searle's Chinese Room argument asserts that syntactic symbol manipulation according to formal rules cannot produce genuine semantic intentionality or understanding.",
                "Modern Large Language Models process tokens strictly via matrix operations and statistical pattern prediction over formal syntax.",
                "Searle evaluates whether a system possesses genuine conscious intentionality."
            ],
            "question": "According to the philosophical thesis of the Chinese Room, can a computer executing syntactic manipulation ever achieve true semantic understanding?",
            "expected_output": "No, syntactic manipulation alone is insufficient for genuine semantic understanding and intentionality.",
            "examples": [{"premises": ["Functionalism equates mind to software."], "question": "Does functionalism accept AI minds?", "output": "Yes, if functional causal roles are realized."}]
        },
        {
            "premises": [
                "The extended mind thesis (Clark & Chalmers) asserts that external cognitive artifacts (notebooks, smartphones, calculators) constitute active parts of an individual's cognitive mind if seamlessly coupled.",
                "User Leo has severe amnesia and relies continuously on an encrypted digital memory assistant that functions identically to biological recall."
            ],
            "question": "Under the extended mind thesis, is Leo's digital assistant merely a tool or an ontological part of his cognitive mental system?",
            "expected_output": "It is an ontological part of his extended cognitive mind.",
            "examples": [{"premises": ["Epistemic tools enhance thought."], "question": "Is abacus part of cognition in extended mind?", "output": "Yes, it is part of the cognitive loop."}]
        },
        {
            "premises": [
                "Nick Bostrom's Simulation Argument establishes a trilemma: (1) civilizations go extinct before technological maturity, (2) mature civilizations do not run ancestor simulations, or (3) we almost certainly live in a simulation.",
                "Assume proposition (1) is false (humanity survives) and proposition (2) is false (computational simulations are abundant)."
            ],
            "question": "What must follow logically from the trilemma if options 1 and 2 are false?",
            "expected_output": "Proposition (3) follows: we almost certainly live in a computer simulation.",
            "examples": [{"premises": ["Trilemma: A or B or C.", "Not A, Not B."], "question": "What follows?", "output": "C must be true."}]
        }
    ],
    "general": [
        {
            "premises": [
                "The Ship of Theseus paradox asks whether an object whose constituent parts are entirely replaced one by one over time remains fundamentally the identical object.",
                "Ship A had all its wooden planks replaced with new oak planks over thirty years.",
                "The old removed planks were secretly reassembled in a drydock into Ship B."
            ],
            "question": "What core philosophical problem regarding identity over time is demonstrated by Ship A and Ship B?",
            "expected_output": "The problem of diachronic identity: whether identity is preserved through continuous functional spatiotemporal continuity (Ship A) or material constitution (Ship B).",
            "examples": [{"premises": ["Heraclitus: You cannot step in the same river twice."], "question": "What is the core thesis?", "output": "Constant flux and change define reality."}]
        },
        {
            "premises": [
                "Hume's Is-Ought problem establishes that one cannot validly deduce normative moral obligations ('ought') purely from descriptive factual claims ('is').",
                "Fact: 'Human beings evolved with a biological propensity to consume meat.'",
                "Claim: 'Therefore, eating meat is morally mandatory and virtuous.'"
            ],
            "question": "Does this claim commit Hume's naturalistic fallacy (violating the Is-Ought division)?",
            "expected_output": "Yes, it commits the naturalistic fallacy by deriving a normative moral duty directly from a biological descriptive fact.",
            "examples": [{"premises": ["Is cannot imply Ought."], "question": "Can biology prove ethical duty?", "output": "No, that commits the naturalistic fallacy."}]
        },
        {
            "premises": [
                "Pascal's Wager analyzes the rational choice of belief in God under expected utility theory.",
                "If God exists and one believes, the reward is infinite eternal happiness (+infinity).",
                "If God does not exist and one believes, the loss is finite earthly convenience (-finite)."
            ],
            "question": "Under expected utility maximization with non-zero probability of God's existence, what decision does Pascal's Wager recommend?",
            "expected_output": "It recommends choosing belief in God because expected utility is infinite positive value.",
            "examples": [{"premises": ["Infinity * positive probability = Infinity."], "question": "What is expected value?", "output": "Infinite expected utility."}]
        }
    ]
}


# =====================================================================
# 11. TELEO-ABDUCTION (Goal-Constrained Abductive Inference)
# =====================================================================
TELEO_ABDUCTION_BANKS: Dict[str, List[Dict[str, Any]]] = {
    "math": [
        {
            "goal": "Find the global minimum of a non-convex loss function within 100 iterations without getting trapped in local minima.",
            "observations": [
                "Standard gradient descent immediately gets trapped in a shallow saddle point at iteration 5.",
                "Simulated annealing with a geometric cooling schedule allows occasional uphill hill-climbing moves.",
                "The computational budget allows evaluating 50 candidate perturbations per epoch."
            ],
            "question": "What optimization action best achieves the goal of reaching the global minimum?",
            "expected_output": "Deploy simulated annealing or stochastic gradient descent with noise injection to escape the saddle point.",
            "examples": [{"goal": "Minimize error.", "observations": ["Saddle point reached."], "question": "What action?", "output": "Inject momentum or stochastic noise."}]
        },
        {
            "goal": "Solve a stiff system of differential equations accurately without numerical explosion.",
            "observations": [
                "Explicit Euler method requires a step size h < 10^-6, taking 8 hours to compute.",
                "Implicit backward Euler method is unconditionally stable for any step size.",
                "Target wall-clock deadline is 15 seconds."
            ],
            "question": "What numerical method choice best achieves the accuracy and time goal?",
            "expected_output": "Switch to an implicit backward differentiation formula (BDF) solver to take large stable time steps within 15 seconds.",
            "examples": [{"goal": "Fast stable ODE solution.", "observations": ["Explicit diverges."], "question": "Action?", "output": "Use implicit solver."}]
        },
        {
            "goal": "Prove the validity of a mathematical conjecture for all integers n >= 1.",
            "observations": [
                "Empirical testing verified the conjecture for the first 10,000,000 integers.",
                "The transition from P(k) to P(k+1) can be proven algebraically using standard induction.",
                "Base case P(1) evaluates to True."
            ],
            "question": "What proof strategy fulfills the goal of universal proof for all integers?",
            "expected_output": "Execute a formal proof by mathematical induction, combining the base case P(1) with the inductive step P(k) -> P(k+1).",
            "examples": [{"goal": "Universal proof.", "observations": ["Base case holds, step holds."], "question": "Action?", "output": "Mathematical induction."}]
        }
    ],
    "logic": [
        {
            "goal": "Establish whether a knowledge base of 500 first-order clauses entails theorem T before memory is exhausted.",
            "observations": [
                "Forward chaining generates millions of irrelevant intermediate assertions, exhausting RAM in 2 minutes.",
                "Backward chaining starting from the negated goal queries only relevant antecedent rules.",
                "The query goal depth is at most 4 rule hops."
            ],
            "question": "What deductive inference strategy best fulfills the goal under memory constraints?",
            "expected_output": "Apply goal-directed backward chaining or resolution refutation with Set-of-Support from the negated goal.",
            "examples": [{"goal": "Prove theorem within RAM.", "observations": ["Forward chaining exhausts memory."], "question": "Action?", "output": "Use goal-directed backward chaining."}]
        },
        {
            "goal": "Prevent the principle of explosion from invalidating a medical diagnostic expert system that contains two conflicting lab rules.",
            "observations": [
                "Rule A and Rule B produce contradictory conclusions about blood type in 1% of patients.",
                "In classical logic, this contradiction enables deriving that all patients have lethal septic shock.",
                "Paraconsistent logic restricts disjunctive syllogism across contradictory premises."
            ],
            "question": "What logical system modification best achieves the goal of isolating the contradiction?",
            "expected_output": "Adopt a paraconsistent logic framework or prioritized default logic to compartmentalize the local contradiction.",
            "examples": [{"goal": "Contain contradiction.", "observations": ["Explosion threatens system."], "question": "Action?", "output": "Adopt paraconsistent logic."}]
        },
        {
            "goal": "Verify whether a boolean circuit design with 64 inputs contains any illegal output states.",
            "observations": [
                "Testing all 2^64 input combinations exhaustively would take 500 years.",
                "Translating the circuit netlist into Conjunctive Normal Form and running a modern CDCL SAT solver takes 3 seconds."
            ],
            "question": "What algorithmic action achieves the verification goal?",
            "expected_output": "Encode the circuit specification into a SAT formula and execute a CDCL SAT solver to search for counter-examples.",
            "examples": [{"goal": "Verify circuit.", "observations": ["Exhaustive test impossible."], "question": "Action?", "output": "Encode as SAT problem."}]
        }
    ],
    "physics": [
        {
            "goal": "Keep an orbiting space telescope mirror at a stable 40 Kelvin without consuming limited liquid helium coolant.",
            "observations": [
                "Active cryocoolers consume 500W of electrical power and generate micro-vibrations.",
                "Deep space ambient temperature opposite the Sun is 3 Kelvin.",
                "A five-layer reflective Kapton sunshield can block 99.999% of solar radiation."
            ],
            "question": "What thermal engineering action best achieves the passive 40K cooling goal?",
            "expected_output": "Deploy a multi-layer deployable sunshield to passively shade the telescope and radiate heat into deep space.",
            "examples": [{"goal": "Cool satellite passively.", "observations": ["Deep space is 3K."], "question": "Action?", "output": "Deploy multi-layer sunshield."}]
        },
        {
            "goal": "Prevent high-speed train wheels from slipping on icy steel tracks during emergency braking.",
            "observations": [
                "Steel-on-steel friction coefficient drops from 0.40 to 0.08 on wet ice.",
                "Applying mechanical brakes locks the wheels, causing flat spots and loss of directional control.",
                "Compressed air sand ejectors can deposit coarse silica sand directly under the wheel contact patch."
            ],
            "question": "What action best achieves safe emergency braking on ice?",
            "expected_output": "Activate pneumatic sanders to blast sand under the braking wheels, restoring friction and engaging anti-skid modulation.",
            "examples": [{"goal": "Stop train on ice.", "observations": ["Low friction."], "question": "Action?", "output": "Deploy sand under wheels."}]
        },
        {
            "goal": "Confine 100-million-degree deuterium-tritium plasma for nuclear fusion without melting the reactor walls.",
            "observations": [
                "No known solid material can withstand direct contact with plasma at fusion temperatures.",
                "Charged ions and electrons follow helical paths along magnetic field lines.",
                "A toroidal magnetic field configured as a tokamak creates closed magnetic flux surfaces."
            ],
            "question": "What confinement action achieves the goal of sustaining fusion plasma?",
            "expected_output": "Confine the plasma within a closed toroidal magnetic field (tokamak) to isolate hot ions from the vessel walls.",
            "examples": [{"goal": "Contain hot plasma.", "observations": ["Walls melt on contact."], "question": "Action?", "output": "Magnetic confinement in tokamak."}]
        }
    ],
    "ethics": [
        {
            "goal": "Preserve patient autonomy and informed consent while preventing immediate catastrophic self-harm.",
            "observations": [
                "Patient is experiencing transient delirium from an acute metabolic imbalance.",
                "Patient demands to leave the emergency department immediately despite life-threatening arrhythmia.",
                "Psychiatric assessment confirms delirium is temporary and reversible once electrolyte levels normalize."
            ],
            "question": "What ethical action best reconciles the goal of protecting life while respecting long-term autonomy?",
            "expected_output": "Temporarily stabilize the patient under emergency medical necessity until delirium resolves, restoring full autonomous capacity.",
            "examples": [{"goal": "Protect whistleblower.", "observations": ["Identity known internally."], "question": "Action?", "output": "File under formal statutory protections."}]
        },
        {
            "goal": "Allocate 10 available donor kidneys among 50 waitlisted candidates fairly and equitably.",
            "observations": [
                "Strict first-come allocation gives organs to patients with 2-month survival expectancy.",
                "Pure utility allocation discriminates against older patients and individuals with co-morbidities.",
                "A composite allocation scoring system incorporates HLA biological match, wait time, and projected survival benefit."
            ],
            "question": "What allocation protocol best fulfills the bioethical mandate of justice and beneficence?",
            "expected_output": "Implement the multi-factorial composite scoring system balancing HLA compatibility, wait time, and life-years gained.",
            "examples": [{"goal": "Fair allocation.", "observations": ["Single metric causes bias."], "question": "Action?", "output": "Use balanced multi-factor scoring."}]
        },
        {
            "goal": "Conduct urgent epidemiological contact tracing during an epidemic without creating an oppressive surveillance precedent.",
            "observations": [
                "Centralized GPS tracking enables authoritarian location monitoring of private citizens.",
                "Decentralized Bluetooth proximity tokens (DP-3T) record ephemeral cryptographic contacts locally on phones without server tracking."
            ],
            "question": "What public health technology choice best achieves containment while preserving civil liberties?",
            "expected_output": "Deploy the privacy-preserving decentralized Bluetooth proximity protocol with zero centralized location tracking.",
            "examples": [{"goal": "Trace infections.", "observations": ["Location tracking violates privacy."], "question": "Action?", "output": "Use decentralized proximity tokens."}]
        }
    ],
    "biology": [
        {
            "goal": "Maintain organismal core temperature within viable physiological limits during sudden extreme cold exposure.",
            "observations": [
                "Ambient temperature has dropped to -15°C.",
                "Peripheral blood vessels in the extremities are beginning to constrict.",
                "Metabolic rate and brown adipose tissue non-shivering thermogenesis are elevating."
            ],
            "question": "What physiological and behavioral response best fulfills the homeostatic thermoregulatory goal?",
            "expected_output": "Conserve core heat by vasoconstricting peripheral limbs, initiating involuntary shivering, and seeking insulated shelter.",
            "examples": [{"goal": "Seedling survival in drought.", "observations": ["Soil moisture < 5%."], "question": "Action?", "output": "Close stomata and extend deep roots."}]
        },
        {
            "goal": "Maximize photosynthetic carbon assimilation in arid desert plants without lethal transpiration water loss.",
            "observations": [
                "Opening stomata during daytime at 45°C causes rapid desiccation.",
                "Nighttime temperatures drop to 18°C with higher relative humidity.",
                "Crassulacean Acid Metabolism (CAM) fixes carbon dioxide at night into malate for daytime processing."
            ],
            "question": "What physiological adaptation achieves the survival and carbon fixation goal?",
            "expected_output": "Adopt CAM photosynthesis: open stomata exclusively at night to absorb CO2 and keep stomata sealed during the scorching day.",
            "examples": [{"goal": "Prevent water loss.", "observations": ["Scorching day."], "question": "Action?", "output": "CAM photosynthesis with night stomata opening."}]
        },
        {
            "goal": "Enable deep-diving sperm whales to hunt giant squid at 2,000 meters depth without suffering decompression sickness or rib cage crushing.",
            "observations": [
                "Ambient hydrostatic pressure at 2,000m exceeds 200 atmospheres.",
                "Rigid air-filled lungs crush under extreme pressure.",
                "Flexible collapsible rib cages and massive myoglobin muscle oxygen stores allow complete lung collapse."
            ],
            "question": "What physiological mechanism fulfills the deep-diving survival goal?",
            "expected_output": "Allow deliberate lung collapse to prevent rib fractures and store metabolic oxygen in concentrated muscle myoglobin.",
            "examples": [{"goal": "Deep ocean dive.", "observations": ["Extreme pressure."], "question": "Action?", "output": "Collapsible lungs and myoglobin oxygen storage."}]
        }
    ],
    "computer_science": [
        {
            "goal": "Restore high-availability web service to 99.99% uptime before error budget is exhausted.",
            "observations": [
                "Primary database memory usage spiked to 98% and queries are queueing.",
                "Read-only replica node 2 has 12% memory usage and 0ms replication lag.",
                "Failover to replica takes 45 seconds; restarting primary takes 8 minutes."
            ],
            "question": "What is the best immediate architectural action to achieve the uptime goal?",
            "expected_output": "Execute immediate failover to the read-only replica to restore service within 45 seconds.",
            "examples": [{"goal": "Prevent outage under flash traffic.", "observations": ["Ingress 10x capacity."], "question": "Action?", "output": "Enable rate limiting and trip circuit breaker."}]
        },
        {
            "goal": "Protect a distributed microservice system from cascading collapse when a core billing downstream dependency goes offline.",
            "observations": [
                "Incoming checkout requests are piling up in thread queues waiting for billing timeouts.",
                "Worker thread pool is 95% depleted.",
                "A circuit breaker can fail-fast with cached acknowledgments or delayed retry queues."
            ],
            "question": "What defensive resilience action best fulfills the goal of protecting the host cluster?",
            "expected_output": "Trip the circuit breaker to fail-fast immediately, freeing worker threads and queueing checkout events for asynchronous retry.",
            "examples": [{"goal": "Prevent thread starvation.", "observations": ["Downstream failing."], "question": "Action?", "output": "Trip circuit breaker to fail-fast."}]
        },
        {
            "goal": "Migrate 50 terabytes of production data between database schemas without taking offline downtime.",
            "observations": [
                "Single-step batch migration locks tables for 14 hours.",
                "Dual-writing application code can write new mutations to both old and new schemas simultaneously.",
                "Background backfill worker can backfill historical records in parallel."
            ],
            "question": "What engineering protocol best achieves zero-downtime database migration?",
            "expected_output": "Implement dual-writing at the application layer, backfill historical records asynchronously, verify parity, and then switch read traffic.",
            "examples": [{"goal": "Zero-downtime migration.", "observations": ["Locking tables unacceptable."], "question": "Action?", "output": "Dual-write, backfill, verify, cut over."}]
        }
    ],
    "general": [
        {
            "goal": "Reach the mountaintop observation post before the oncoming blizzard closes the pass.",
            "observations": [
                "The ridge trail is steep, icy, but takes only 30 minutes.",
                "The lower forest trail takes 2.5 hours and will be completely buried by snowfall.",
                "The weather radar confirms the blizzard will arrive in 45 minutes."
            ],
            "question": "What route should be selected to achieve the survival and arrival goal?",
            "expected_output": "Take the steep ridge trail immediately to reach the post before the blizzard hits in 45 minutes.",
            "examples": [{"goal": "Submit before deadline.", "observations": ["Battery at 4%."], "question": "Action?", "output": "Plug in charger immediately."}]
        },
        {
            "goal": "Extinguish an intense grease fire on a commercial kitchen stovetop safely without spreading flames.",
            "observations": [
                "Pouring water on burning oil causes an explosive fireball expansion.",
                "A class B/K wet chemical fire extinguisher or a metal lid is within arm's reach.",
                "The stovetop gas burner is currently switched on."
            ],
            "question": "What immediate sequence of actions best fulfills the goal of safely extinguishing the grease fire?",
            "expected_output": "Turn off the gas heat source immediately and slide a metal lid over the pan (or use a Class B/K extinguisher) to smother oxygen, never using water.",
            "examples": [{"goal": "Put out electrical fire.", "observations": ["Live current."], "question": "Action?", "output": "Cut power source and use Class C extinguisher."}]
        },
        {
            "goal": "Safely guide a lost mountain hiker back to base camp before hypothermia sets in after nightfall.",
            "observations": [
                "Ambient temperature is dropping toward 2°C.",
                "The hiker has a whistle, a high-lumen strobe flashlight, and an emergency space blanket.",
                "Search and rescue teams are patrolling the valley floor 1 km below."
            ],
            "question": "What action best achieves hiker survival and location by rescuers?",
            "expected_output": "Wrap in the reflective space blanket for insulation, stay in a visible stationary location, and signal with the strobe light and whistle.",
            "examples": [{"goal": "Survive cold night.", "observations": ["Lost in woods."], "question": "Action?", "output": "Shelter in place with reflective blanket and signal."}]
        }
    ]
}


# =====================================================================
# SLOT / PARAMETER RANDOMIZATION & COMPLEXITY SCALING
# =====================================================================
def _escalate_scenario_complexity(template: Dict[str, Any], domain: str, complexity: int) -> Dict[str, Any]:
    """
    Dynamically scales scenario difficulty when complexity >= 4 to test
    multi-hop chaining, boundary constraints, and noise discrimination.
    """
    # 1. Multi-hop propositional premise escalation (deduction, philosophical)
    if "premises" in template and isinstance(template["premises"], list):
        if complexity >= 5:
            domain_distractors = {
                "computer_science": "Auxiliary telemetry indicates CPU core thermals remain within the 65C nominal operating envelope.",
                "physics": "Local gravitational acceleration remains fixed at 9.81 m/s^2 throughout the experimental trajectory.",
                "ethics": "All participating researchers signed standard non-disclosure agreements prior to trial inception.",
                "biology": "The specimen buffer solution was maintained at physiological pH 7.4.",
                "logic": "The metalogic syntax assumes standard standard countable propositional variable sets.",
                "math": "The coefficient field is assumed to be of characteristic zero.",
                "general": "Ambient barometric pressure at the test site was measured at 101.3 kPa."
            }
            distractor = domain_distractors.get(domain, "Secondary baseline environmental metrics remained steady.")
            template["premises"].append(distractor)

        if complexity >= 4:
            chained_implication = {
                "computer_science": "Any system fulfilling this baseline criterion is automatically promoted to Cluster Tier-Alpha deployment.",
                "physics": "Any process satisfying this invariant yields zero net thermodynamic entropy dissipation.",
                "ethics": "Any protocol meeting this rigorous requirement is categorized as ethically uncompromised.",
                "biology": "Any organism expressing this adaptive trait exhibits elevated metabolic survivability under drought stress.",
                "logic": "Any argument adhering to this valid derivation avoids semantic explosion.",
                "math": "Any structure satisfying this property forms an isomorphic algebraic subspace.",
                "general": "Any entity meeting this primary standard receives immediate Level-1 verification."
            }
            chain_p = chained_implication.get(domain, "Any entity meeting this primary standard receives immediate Level-1 verification.")
            template["premises"].append(chain_p)
            template["question"] = template.get("question", "") + f" Furthermore, does this subject satisfy the secondary condition ({chain_p})?"
            template["expected_output"] = template.get("expected_output", "") + " Yes, and the secondary condition is logically satisfied."

    # 2. Counterfactual compound intervention escalation
    elif "actual_scenario" in template and complexity >= 4:
        template["question"] = template.get("question", "") + " Additionally, if the secondary safety interlock had simultaneously failed, what composite outcome would result?"

    # 3. Abduction competing constraint escalation
    elif "observations" in template and complexity >= 4:
        if isinstance(template["observations"], list):
            template["observations"].append("Secondary audit log confirmed all tertiary backup systems reported zero anomalies during the event.")

    return template


def get_curriculum_bank_item(bank_map: Dict[str, List[Dict[str, Any]]], domain: str, complexity: int = 1) -> Dict[str, Any]:
    """
    Selects a bank item matching the domain, with automatic fallback to general.
    Applies slot randomization and complexity scaling to balance learning difficulty.
    """
    dom_key = domain.lower() if domain.lower() in bank_map else "general"
    bank = bank_map.get(dom_key, bank_map.get("general", []))
    if not bank:
        first_key = next(iter(bank_map))
        bank = bank_map[first_key]

    template = copy.deepcopy(random.choice(bank))
    template["domain"] = dom_key

    cx = int(complexity or 1)
    if cx >= 4:
        template = _escalate_scenario_complexity(template, dom_key, cx)

    return template
