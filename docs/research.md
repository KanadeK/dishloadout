# Research and differentiation record

## Snapshot

- Research date: 2026-08-23
- Product selected: DishLoadout
- Search surface: public GitHub repository search plus public manufacturer
  loading guidance
- Claim strength: no highly similar project was found in the recorded queries;
  this is not a universal proof of novelty

## Selection constraints

The project had to satisfy all of these conditions:

1. not repeat an existing local project or a previously discussed idea;
2. not be a UI shell, generic checker, developer preflight tool, or another
   scheduling workbench;
3. implement a useful offline function with real failure paths;
4. have a narrow public story that is easy to demonstrate and share;
5. avoid claims requiring unavailable appliance, camera, or laboratory data.

Previously built or discussed work—including SofaPilot, Syncuisine, Query
Quilt, Data XRay Local, README Flightcheck, and ManualCare—was excluded before
GitHub comparison.

## GitHub searches

The exact repository-name query `DishLoadout in:name` returned zero results at
the snapshot date. The description query `"dishwasher loading" in:description`
returned a small set whose closest members were:

| Project | Actual focus | Why it is not highly similar |
| --- | --- | --- |
| [dishmate](https://github.com/cdilga/dishmate) | decision-tree detergent, cycle, maintenance, and troubleshooting advice | no declared rack geometry, collision model, exact assignment, or verifiable plan |
| [kitchen_arrange](https://github.com/eundersander/kitchen_arrange) | Habitat/robotics data collection for kitchen arrangement | research data/simulation rather than a household offline planner |
| [dish-loading-pipeline](https://github.com/BidoCodeHub/dish-loading-pipeline) | robotic perception/manipulation pipeline | camera/robotics/ML problem, not manual reusable geometry |
| [dishwasher_loading_critic](https://github.com/saintaardvark/dishwasher_loading_critic) | experimental ML load critic | image-model critique rather than deterministic construction and verification |
| [epfl-load-flexibility](https://github.com/atdr/epfl-load-flexibility) | demand-side electricity flexibility modeling | appliance scheduling/energy model, unrelated to rack placement |

The differentiation is the combination of user-declared anchor geometry,
keep-outs, tags and loaded footprints; bounded exact optimization; explicit
non-optimal search-limit status; deterministic JSON/SVG/HTML; and scenario-
backed verification.

## Public guidance used to bound the model

The bundled examples encode only user-declared constraints consistent with
general loading guidance:

- [Bosch: How to Load Your Dishwasher](https://www.bosch-home.com/us/experience-bosch/tips-and-tricks/all-articles/how-to-load-your-bosch-dishwasher)
  describes rack placement and keeping spray paths usable.
- [Whirlpool: Properly Loading a Dishwasher](https://producthelp.whirlpool.com/Dishwashers/Product_Info/Dishwasher_Tips_and_Tricks/Properly_Loading_a_Dishwasher)
  describes avoiding nesting/overlap and orienting soiled surfaces toward
  spray.
- [GE Appliances: Dishwasher Loading Tips](https://products.geappliances.com/appliance/gea-support-search-content?contentId=19573)
  provides general rack-loading guidance while emphasizing model variation.

Those sources justify configurable concepts such as declared spray-facing tags
and keep-outs. They do not justify simulating wash performance. A model-specific
owner manual overrides every sample.

## Popularity hypothesis, not a promise

Dishwasher loading is a relatable visual problem. A script-free shareable plan,
small runnable examples, no cloud setup, and a clear “prove or explicitly stop”
solver story can earn attention more readily than an invisible library. Stars,
traffic, and adoption cannot be guaranteed; the release is optimized for
understandability and reproducibility rather than manufactured metrics.

## Rejected alternatives

- Miniature paint substitution planner: crowded by catalog and color-matching
  tools, with vendor-data maintenance dominating the product.
- Keycap compatibility checker: useful but adjacent commercial and community
  compatibility tools already exist, and authoritative keyboard geometry is a
  data problem.
- Choir standing optimizer: existing academic and commercial optimization
  surfaces made the gap narrower and harder to demonstrate truthfully.
- Camera-based dishwasher assistant: visually attractive but would be an
  unverified ML shell without calibration data, privacy work, and reliable 3D
  reconstruction.
