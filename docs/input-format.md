# Scenario v1 and Plan v1

DishLoadout treats both files as untrusted UTF-8 JSON. Inputs are limited to
1 MiB, reject unknown fields, reject non-finite numbers, and fail before search
or verification when malformed.

## Coordinates and units

- All geometry is in millimetres.
- Each rack is a separate top-view plane with origin `(0, 0)` at its upper-left.
- A position's `x_mm` and `y_mm` are the centre of the loaded footprint.
- Orientation `0` uses the declared footprint width/depth; `90` swaps them.
- Rectangles may touch edges but their interiors may not overlap.
- A loaded footprint must remain inside its rack and outside every keep-out.

## Scenario v1 root

| Field | Type | Contract |
| --- | --- | --- |
| `schema_version` | integer | exactly `1` |
| `name` | string | 1–100 characters; displayed after escaping |
| `search` | object | exact-search node budget |
| `racks` | array | 1–4 rack planes |
| `items` | array | 1–64 declarations; expanded total at most 64 |

`search.max_nodes` is an integer from 1 through 5,000,000. Reaching the budget
before proof completes produces `search-limit`, `optimal: false`, and exit 4.

## Rack

| Field | Type | Contract |
| --- | --- | --- |
| `id` | slug | unique across racks |
| `width_mm`, `depth_mm` | number | finite, positive, at most 2,000 |
| `max_height_mm` | number | finite, positive, at most 1,000 |
| `keepouts` | array | 0–32 in-bounds rectangles |
| `positions` | array | at least one; at most 128 across all racks |

A slug uses lowercase ASCII letters, digits, and internal hyphens, up to 64
characters.

### Keep-out

`id`, `x_mm`, `y_mm`, `width_mm`, and `depth_mm` define a unique in-rack
rectangle. A keep-out is geometry declared by the profile author; DishLoadout
does not infer spray-arm clearance.

### Position

| Field | Type | Contract |
| --- | --- | --- |
| `id` | slug | globally unique across all racks |
| `x_mm`, `y_mm` | number | anchor centre inside the rack |
| `orientations_deg` | array | unique subset of `[0, 90]` |
| `accepts` | slug array | one or more item kinds |
| `tags` | slug array | reusable profile constraints |
| `max_height_mm` | number | positive and no higher than rack limit |
| `preference` | integer | non-negative tie-breaking cost |

Examples of profile-defined tags are `upper-rack`, `lower-rack`,
`faces-spray`, and `glass-support`. Tags carry no hidden semantics: the solver
only applies set inclusion/exclusion.

## Item declaration

| Field | Type | Contract |
| --- | --- | --- |
| `id` | slug | unique item declaration ID |
| `quantity` | integer | 1–64; all quantities together at most 64 |
| `kind` | slug | must appear in a position's `accepts` to fit there |
| `footprint_width_mm`, `footprint_depth_mm` | number | loaded top-view rectangle |
| `loaded_height_mm` | number | compared with position height |
| `priority` | integer | 1–1,000; first optimization objective |
| `dishwasher_safe` | boolean | must be explicitly true for any candidate |
| `required_tags` | slug array | every tag must be present on the position |
| `forbidden_tags` | slug array | none may be present on the position |

Quantity expansion always produces stable IDs such as `plate-01`, `plate-02`.
The minimum suffix width is two digits.

See [family-dinner.json](../examples/family-dinner.json) for the complete
two-rack example.

## Plan v1

The generated `plan.json` contains:

| Field | Meaning |
| --- | --- |
| `schema_version` | exactly `1` |
| `scenario_name` | must equal the verified scenario name |
| `status` | `full`, `partial`, or `search-limit` |
| `optimal` | true only after completed exact search |
| `objective` | loaded priority, loaded count, preference cost |
| `search` | configured max, visited nodes, pruned branches |
| `assignments` | stable item/rack/position/orientation/bounds records |
| `unassigned` | exact complement of assignments with reason codes |
| `artifacts` | fixed filenames for JSON, SVG, and HTML |

`verify` reparses both documents, regenerates feasible candidates, checks item
coverage, unique positions, bounds and collisions, recomputes the objective,
and reruns the deterministic search. Editing an assignment, reason, objective,
status, search statistic, artifact name, or scenario constraint causes failure.

## Unassigned reason codes

| Code | Meaning |
| --- | --- |
| `NOT_DISHWASHER_SAFE` | the input did not explicitly acknowledge the item |
| `NO_ACCEPTING_POSITION` | no position accepts the item kind |
| `TAG_CONSTRAINT` | kind fits somewhere, but required/forbidden tags do not |
| `HEIGHT_EXCEEDED` | tag-compatible positions are all too short |
| `NO_GEOMETRIC_FIT` | remaining anchors violate bounds or keep-outs |
| `NO_CONFLICT_FREE_POSITION` | candidates exist, but all lose to the exact selected load |
| `SEARCH_NOT_COMPLETED` | the node budget stopped proof before a final decision |
