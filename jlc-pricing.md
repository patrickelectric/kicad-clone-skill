# JLCPCB pricing research

- **Date checked:** 2026-12-05 (America/Sao_Paulo). All JLCPCB pages below were opened on this date unless marked otherwise.
  The PCBA fee table and the PCB capabilities page were opened again on 2026-12-07 and had not changed (fee page still "Last updated on Oct 22, 2026").
- **Numbers the scripts use** live in [profile.toml](profile.toml). This file is the research behind them: when the two disagree, re-check the source page and fix both.
- **Currency:** USD. JLCPCB says "prices may vary slightly due to exchange rate fluctuations" (source: https://jlcpcb.com/help/article/pcb-assembly-price). Re-quote on the live quote page before ordering; the live quote (https://cart.jlcpcb.com/quote) is the only authoritative price. It is a JS app and could not be read here.
- **Purpose:** feed this file to an analysing AI together with the board's BOM, CPL and Gerbers. It lists fees, thresholds, rules, a cost model, a design-for-cost checklist and the data to request.
- **Evidence tags used in this file:**
  - `[JLC]` = read on a JLCPCB page opened on 2026-12-05 (URL given).
  - `[3P]` = third-party page or mirror (named). Treat as indicative.
  - `[INF]` = my inference or arithmetic from `[JLC]` numbers. Formula shown.
  - `[QUOTE]` = read off a live JLCPCB quote or its BOM tool export (section 5.6).
  - `[ENG]` = general engineering practice, not a JLCPCB statement.
  - `[UNVERIFIED]` = could not be confirmed. Do not rely on it.

## 1. How ordering and payment work

### 1.1 Quote and order flow `[JLC]`
Source: https://jlcpcb.com/help/article/how-do-i-place-a-pcba-order (updated Sep 09, 2026).
1. Instant Quote: upload Gerbers. The form auto-detects size, layers and so on. Pick PCB options (layers, thickness, finish, colour, copper, via size, quantity, build time).
2. Toggle "PCB Assembly" on and choose the assembly type (Economic or Standard), the side(s), the quantity and any advanced options (confirm production file, and so on).
3. Review the top and bottom render.
4. Upload the BOM and CPL, then "Process BOM&CPL". Review the matched parts. Select parts manually where "No Parts Selected" appears.
5. Review the placement preview.
6. Save to cart, then Secure Checkout. Enter the shipping address (the country sets the shipping rate), choose a shipping option and pay.

Rules:
- JLCPCB only supports ordering PCB and PCBA together. A PCB cannot be bought separately and then assembled later: "we only assemble PCBs that we fabricate" (https://jlcpcb.com/help/article/pcb-assembly-faqs item 14).
- Only parts you have confirmed in the part-selection step are assembled. A part that is in the BOM but not confirmed is not placed (https://jlcpcb.com/help/article/pcb-assembly-faqs-part-2 item 7).
- Unpopulated or leftover parts are not shipped back with the PCBA order (same page, item 15).
- A part you leave unselected can be hand-soldered by you later (https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype, section "How through-hole parts are charged").
- Files cannot change once the PCB is in production. Before that, support can enable file replacement. It creates a new order and refunds the old one to your JLCPCB balance (same blog, "Changing files after ordering").

### 1.2 What is charged, and when `[JLC]`
Line items shown on the quote:
- **PCB fabrication:** engineering fee plus board fee, with promo pricing at small sizes (section 2).
- **PCBA fees:** setup, stencil, SMT joints, manual (THT) joints, hand-soldering labour, feeder loading, X-ray, packing, handling and other minor fees (table in section 3.1).
- **Components:** price from the parts library, or global sourcing, or consigned.
- **Shipping:** by destination, carrier and weight. Customs and taxes are paid by the customer at destination (section 1.7).
- **Extra review charges:** the "In what cases will there be charged extra?" article lists surcharges that can be added during file review if the order options do not match the Gerbers (https://jlcpcb.com/help/article/in-what-cases-will-there-be-charged-extra, updated Nov 10, 2026). See section 2.4. If a surcharge appears after payment and production has started, it is handled separately.

Payment timing:
- Normal flow: pay at checkout. JLCPCB review of PCB and BOM/CPL runs after payment.
- **Review Before Payment** (https://jlcpcb.com/help/article/review-before-payment-service-for-pcba-orders, Sep 23, 2026):
  - Submit the order without paying and wait for Pending Review, Reviewing, Review Completed, Approved and Awaiting Payment.
  - Any cost change from component replacement, BOM/CPL edits or advanced-option fees is folded into one final amount, so there are no later supplements or refunds.
  - Components are reserved for up to 7 days.
  - An approved order awaiting payment cannot be modified.
- **Conflict:** https://jlcpcb.com/help/article/pcb-assembly-faqs-part-2 (item 9, Sep 09, 2026) still says PCBA orders do not support Review Before Payment. The Sep 23 article is newer. Treat Review Before Payment as available and confirm at checkout.
- Global sourcing parts are paid separately, within 1 hour of submitting the parts order (section 1.5).

### 1.3 Payment methods `[JLC]`
Source: https://jlcpcb.com/help/article/what-payment-methods-are-available (Nov 10, 2026).
- PayPal, including "pay with debit or credit card" on the PayPal page.
- Credit/debit card. JLCPCB says it does not store card details.
- JLC Balance (bank wire into a JLCPCB balance, then pay from it).
- Google Pay and Apple Pay.
- iDEAL (Netherlands, EUR only) and Klarna (selected EU countries).
- "Pay by Others": share a payment link with a purchaser or friend.

### 1.4 Coupons `[JLC]`
Sources: https://jlcpcb.com/help/article/new-customer-coupons (Nov 10, 2026) and https://jlcpcb.com/help/article/how-do-i-use-a-coupon-for-my-order.
- Every customer gets $25 of SMT coupons each month: $6 and $9 "SMT Special Offer" coupons (order over $1, excluding shipping) and a $10 PCBA coupon that needs EasyEDA-exported files.
- New customers get a $123 package including a $10 SMT coupon, a $6 PCB coupon, a $7 stencil coupon and a $10 shipping coupon (shipping over $15).
- Coupons apply once per batch and are not combinable or refundable. Unused remainder is lost. A coupon may need region or file conditions.
- `[INF]` The EasyEDA condition rules out the $10 coupon for KiCad/Altium exports. The $6 and $9 SMT coupons look usable. Check at checkout. These offsets are small against the ~$150+ Standard assembly estimate in section 5.

### 1.5 How parts are bought `[JLC]`
Sources: https://jlcpcb.com/help/article/how-to-use-jlcpcb-global-sourcing-parts-service (Sep 09, 2026), https://jlcpcb.com/help/article/how-to-build-your-own-parts-library-in-jlcpcb, https://jlcpcb.com/help/article/what-is-jlcpcb-parts-pre-order-service, https://jlcpcb.com/help/article/pcb-assembly-faqs-part-2.
- **In-stock JLCPCB library parts** (Basic, Preferred Extended, Extended). Bought automatically inside the PCBA order.
  - Price comes from the library with quantity breaks.
  - Order quantity is the BOM quantity (times boards) plus attrition, but at least the part's minimum assembly quantity. Unused parts are discarded, not shipped (faq-part-2 item 4).
  - `[3P]` For common passives the mirror data (cdfer, section 7) shows "minimum assembly qty 20, attrition 10" on most 0402/0603/0805 chip resistors and capacitors. Each part page shows the real values.
- **Pre-order / "My Parts Lib":** buy parts ahead into your private inventory at JLCPCB, usable only for your later PCBA orders. They cannot be shipped to you.
  - Basic parts can be pre-ordered, with a minimum quantity.
  - In-stock Extended parts have no minimum.
  - Non-stock Extended parts require a pre-order with a minimum quantity.
- **Global sourcing** (parts not in the JLC library or out of stock):
  - Paid separately, within 1 hour of submitting. Cart shows library parts and global-sourcing parts separately.
  - Reviewed in 1 to 3 business days. Purchasing normally takes 9 to 20 business days. Parts must reach the JLCPCB warehouse before assembly can use them.
  - Cannot be cancelled or returned after payment. The seller's minimum order and the attrition allowance are added by the system. Example from JLCPCB: a part with MOQ 443 buys 443 even if 10 are needed (https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype).
  - Leftovers stay in your private library for future PCBA orders. Not shippable to you except by paid pickup, which is discouraged.
  - No shipping charge for global sourcing parts except oversize or overweight packages.
  - Some part types carry extra customs of 3% to 30% (relays, filters, attenuators, modules, cables). Switches, fuses, GDTs, connectors and batteries may need a commodity inspection fee of $20 per kind plus 3C certification fees.
  - "Separated" parts that are not on tape and reel and need manual handling: $0.017 per pin for parts with 5 pins or fewer, maximum $0.078 per part above 5 pins.
- **Consigned parts** (you ship your own parts to JLCPCB). Source: https://jlcpcb.com/help/article/how-to-consign-parts-to-jlcpcb (updated Dec 02, 2026):
  - From outside mainland China: ship to the JLCPCB Hong Kong warehouse after JLCPCB approves the declared price (reviewed within 2 business days). JLCPCB treats it as a sale to JLCPCB at market price.
  - You pay up front a refundable deposit (import duty plus 13% import VAT on declared value plus duty, refunded after the PCBA order ships) and a non-refundable handling fee of 2% of declared value, minimum $10 per shipment.
  - Free storage for 3 years. Retrieval costs 30% of component value, minimum $30. Unused parts after 3 years are forfeited.
  - JLCPCB's own blog advises that turnkey sourcing is usually better value for prototypes (https://jlcpcb.com/blog/pcba-cost-breakdown, FAQ). `[INF]` Consignment is only worth considering for a part JLCPCB cannot source at all.

### 1.6 Minimum quantities and build time `[JLC]`
Sources: https://jlcpcb.com/capabilities/pcb-assembly-capabilities, https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype.
- PCB fabrication minimum: 5 bare boards per order (blog). PCBA can be as low as 2 boards.
- Economic PCBA is 2 to 50 pcs (2 to 30 for some thickness, colour and finish combinations, see 3.2). Standard PCBA is 2 to 80,000 pcs.
- Build time for assembly: Economic 1 to 3 days, Standard 4 days or more (capabilities page). Quote pages can show longer (the blog's test board quoted 3 to 4 days for both).
- PCB fab time, 4-layer up to 100x100 mm with default options: 2 to 5 days (https://jlcpcb.com/help/article/pcb-fabrication-services-and-production-time).
- Panelised PCBA: quantity entered counts panels, not boards.

### 1.7 Shipping, customs, taxes
- Shipping is computed from board weight, destination country and shipping method. On the quote page set "Ship to", then open "Shipping Estimate" under "Charge Details". The final charge appears at checkout (https://jlcpcb.com/help/article/how-much-does-shipping-cost, Nov 10, 2026). No price-per-kg table is published. `[UNVERIFIED]` carrier rates for Brazil.
- Duties and taxes are the customer's responsibility. JLCPCB does not predict or control them. Customs may delay delivery. Brazil needs an identification number (CPF or tax ID) (https://jlcpcb.com/help/article/customs,-duties-and-taxes, Nov 10, 2026). Its table lists thresholds: Brazil 0 USD, US 0 USD, EU 0-150 EUR (JLCPCB collects VAT for individuals), UK 0-135 GBP.
- **Brazil, from Receita Federal** (https://www.gov.br/receitafederal/pt-br/assuntos/aduana-e-comercio-exterior/manuais/remessas-postal-e-expressa/preciso-pagar-impostos-nas-compras-internacionais/quais-sao-os-impostos-devidos, updated 14/09/2026):
  - Purchases up to US$3,000 fall under the simplified regime (RTS).
  - On sites **not** certified in Remessa Conforme (PRC), or purchases by a company (PJ): Imposto de Importação is 60% of (product + freight + insurance), with no discount and no US$50 exemption.
  - ICMS is always charged at 17% to 20% by state. It is computed "por dentro": ICMS = (value + II) / (1 - rate) x rate.
  - I searched the Receita page listing PRC-certified companies (https://www.gov.br/receitafederal/pt-br/assuntos/aduana-e-comercio-exterior/manuais/remessas-postal-e-expressa/empresas-certificadas-no-programa-remessa-conforme-prc) and found no JLCPCB or LCSC entry. There is also a separate list of "platforms in implementation" that I did not open. `[UNVERIFIED]` that JLCPCB is outside PRC. Check at checkout.
  - `[INF]` Landed multiplier = (1 + 0.60) / (1 - ICMS rate) = 1.928 at 17% and 2.000 at 20%, applied to the declared value. How JLCPCB declares the value of an assembled board (parts plus fab, or something else) is `[UNVERIFIED]`.
  - Consequence for the analysis: reducing what is shipped (fewer boards, fewer spares, cheaper BOM) pays about double. Splitting into several small parcels does not avoid the 60% for a non-PRC site or a PJ buyer.
- US note (for completeness): threshold 0 USD, and JLCPCB points to a separate tariff document. Not researched further.

## 2. PCB fabrication cost drivers and thresholds

Note on pricing sources: JLCPCB publishes promo anchors and surcharge rules but not a full price table (the price comes from the live quote). Numbers below that are not `[JLC]` are marked.

### 2.1 Base price anchors
| Item | Figure | Source |
|---|---|---|
| "Standard Prototype PCB": 1-4 layers, 5 pcs, 100x100 mm | "From $2.00" | `[JLC]` https://jlcpcb.com/ads/pcb-prototype |
| "Advanced Multilayer PCB": 6-8 layers, 5 pcs, 50x50 mm | "From $2.00" | `[JLC]` same page |
| 4-layer, 5 pcs, 50x50 mm, default options (1.6 mm, HASL, tented vias) | "Special Offer $7.00" in the quote's Charge Details, read 2026-09-14 | `[3P]` https://tscircuit.com/pixalynx/pixal-gps/blob/research/jlcpcb-stackup.md (read from the live quote page by its author). **Conflicts with "from $2.00" for 4 layers.** The $2 price applies to 1-2 layers (the JLCPCB blog says "$2 for 1-2 layer boards up to 100x100 mm"). |
| 2-layer, 5 pcs, HASL or OSP: $2.00. 10 pcs: $5.00. 30 pcs: $10.70 to $11.00. 100 pcs: $40.70 to $42.00 | snapshot 2026-10-01 | `[3P]` search-result snippet of https://github.com/fabPlane/gb-devcart/blob/main/docs/jlcpcb-pricing.md (page not opened) |
| Exceeding 100x100 mm | "increases both raw material and processing costs". Example from a Japanese blog: 120x50 mm 4-layer about $27 | `[JLC]` https://jlcpcb.com/blog/custom-pcb-cost (qualitative). The $27 example is `[3P]` (search snippet of burariweb.info, not opened). |
| Single boards up to 102x102 mm get a "special price" (promo). If panelised (V-cut or routed lines between boards), it reverts to engineering fee plus board fee | | `[JLC]` https://jlcpcb.com/help/article/in-what-cases-will-there-be-charged-extra, item 7 |
| Volume FR4 (1/2/4 layers): the temporary tier surcharges on large orders (over 50 m2) were removed on Aug 03, 2026 | | `[JLC]` https://jlcpcb.com/news/jlcpcb-fr4-pcb-price-adjustment-august2026 |

### 2.2 Cost levers, thresholds and what they do
"Cheap tier" = values JLCPCB cites as not triggering surcharges. All `[JLC]` unless marked.

| Driver | Cheap / default | Costs more when | Notes and sources |
|---|---|---|---|
| Board size | each board <= 100x100 mm (promo). Panelised design reverts to the normal price (up to 102x102 mm single board has the special price) | > 100 mm. Area > 650 cm2 per board: extra charge per 50 cm2 and $57.46 PCBA "Large size" fee. Length >= 60 cm: +$31.43 per design (prototype) | https://jlcpcb.com/help/article/in-what-cases-will-there-be-charged-extra items 7, 14, 15; https://jlcpcb.com/help/article/pcb-assembly-price |
| Very small boards | | <= 3 cm on a side, delivered as single PCB: extra charge. Below 15 mm per board in a V-cut panel: extra V-cut fee. Burr removal $0.02/pc (1.5-3 cm) or $0.05/pc (< 1.5 cm) | same article, items 2, 6, 10 (the fee tables were images, so the item-10 dollar amounts are `[UNVERIFIED]`) |
| Layer count | 2 layers (cheapest). 4 layers are within the promo | 6+ layers are priced higher. Max 32. JLCPCB says 1-6 layers offer the best balance of cost, lead time and reliability | https://jlcpcb.com/capabilities/Capabilities (FAQ). Economic PCBA supports 2, 4 or 6 layers only |
| Thickness | 1.6 mm standard. FR4 options 0.4/0.6/0.8/1.0/1.2/1.6/2.0 mm | non-standard thickness: "special process" surcharge can apply. JLCPCB blog: "non-standard thickness (< 0.8 mm or > 2.0 mm) requires extra plating cycles and raw material surcharges". Economic PCBA only 0.8-1.6 mm | https://jlcpcb.com/blog/custom-pcb-cost; capabilities page |
| Copper weight | 1 oz outer, 0.5 oz inner (default) | 2 oz outer or inner: surcharge. Multilayer outer is 1 oz or 2 oz only. 2-layer can do 2/2.5/3.5/4.5 oz | blog above; capabilities page |
| Min trace / space | >= 5/5 mil on 1-2 layers; >= 4/4 mil on 4 layers; >= 3.5/3.5 mil on 6+ layers (blog guidance) | 3.0-3.5 mil on multilayer: +20% of order amount for 4-8 layers, +30% for 10+ layers. Capability floor is 3.5 mil (3 mil in BGA fan-out) | "In what cases" item 14; capabilities page; blog |
| Drill / via size | >= 0.3 mm hole standard. For 4+ layers, blog says 0.2 mm hole (0.45 mm pad) has no micro-via premium | holes < 0.3 mm cost more. The capabilities page says 0.2/0.25 mm holes with via diameter < 0.45 mm cost more, and 0.1/0.15 mm holes cost more at any via size. 0.1 mm microvias need thickness <= 1 mm and ENIG or OSP. Preferred minimum via hole 0.2 mm. You must select the matching "via size" option on the order or the fee is added at review | "In what cases" item 4; capabilities page; blog |
| Drill count | | over 150,000 holes per m2: extra cost | "In what cases" item 9 |
| Via treatment | tented vias (soldermask-plugged, default) | via-in-pad = "Epoxy Filled & Capped" or copper-paste fill (POFV). Default and included on 6+ layers. On a 4-layer 5-pc order: Via Covering $16.73 + Via Plating Method $3.31 = about +$20 | Capabilities page for the process. Dollar figures `[3P]` (tscircuit research doc, 2026-09-14). Vias in pads without POFV let solder wick into the hole: https://jlcpcb.com/help/article/pcb-assembly-faqs-part-2 item 17 |
| Surface finish | **OSP free** from 2 layers up (news Jul 31, 2026). HASL leaded / lead-free HASL | ENIG: JLCPCB says the premium is about $20 per m2 and ENIG is no longer free. `[3P]` small-board quotes show a flat about +$16.60 to +$16.80 per order for ENIG 1u". Extra charge if ENIG area > 30% (top+bottom) of board area: $0.8992/m2 per 1% (1u") or $1.7985/m2 per 1% (2u") over 30%. HASL is not supported for 6+ layers, thickness <= 0.4 mm, RF and FPC | https://jlcpcb.com/news/jlcpcb-pcb-osp-finish; https://jlcpcb.com/blog/osp-pcb-surface-finish; "In what cases" item 5. **Economic PCBA's finish table lists HASL and ENIG, not OSP** (https://jlcpcb.com/capabilities/pcb-assembly-capabilities). Whether OSP is allowed on Economic orders is `[UNVERIFIED]` |
| OSP constraints | | shelf life about 3 months unopened. Up to 2 reflow + 2 wave cycles. Not for gold fingers. JLCPCB cautions on castellated holes. Solder within about 48 h per the Chinese-language announcement | https://jlcpcb.com/news/jlcpcb-pcb-osp-finish; https://www.jlc.com/portal/factoryVisitDetails/62511 |
| BGA / fine pitch pads | | BGA pad diameter 0.2-0.25 mm requires ENIG. Min BGA pad 0.2 mm | capabilities page |
| Solder mask colour | green (default, no charge) | other colours "typically incur a small surcharge". Black and white have a 0.13 mm minimum mask bridge versus 0.10 mm for the other colours. Economic PCBA colour limits in 3.2 | https://jlcpcb.com/blog/pcba-cost-breakdown (FAQ); capabilities page |
| Impedance control | none, or standard stack-up | available on 4-32 layers, tolerance +/-10%. A special stack-up is not supported on Economic PCBA. `[3P]` The tscircuit doc says JLC04161H-7628 is the stack-up the calculator flags as lowest cost and fastest. Fee amount `[UNVERIFIED]` | capabilities page; https://tscircuit.com/pixalynx/pixal-gps/blob/research/jlcpcb-stackup.md |
| Blind / buried / HDI | none | HDI (laser blind vias 0.075-0.15 mm, 1-3 step) and buried vias exist. "typically require DFM review and may increase both cost and production time" | capabilities page (FAQ) |
| Castellated holes, edge plating, gold fingers | none | extra cost. Edge plating needs ENIG (HASL not supported), at least 3 breaks and min size 10x10 mm. `[3P]` Edge plating about +$50.28 on a 4-layer 5-pc 50x50 mm quote. These force Standard PCBA | capabilities page; blog; tscircuit doc |
| Slots / routing | | slot width <= 1 mm with path >= 80 m/m2, or wider slots with path >= 120 m/m2: routing fee. Mixed widths bill at the narrow rate. Rectangular holes without rounded corners are not supported | "In what cases" item 3; capabilities page |
| Outline | simple rectangle, routed | complex outlines raise routing time | not quantified on JLC pages |
| Test points | | >= 8,000 test points per board: fee | "In what cases" item 13 |
| Different designs in one Gerber | one design | each extra design adds a fee, and also a panel fee on the PCBA side | "In what cases" item 1 |
| Order number marking | **Gone since May 2026**: no mark is added by default, so there is no "remove order number" fee | a 2D barcode/serial number is a free selectable option | https://jlcpcb.com/help/article/how-to-mark-on-pcb (May 22, 2026) |
| Material | standard FR-4 (TG130-TG150), "Grade A laminates" | High-TG FR-4 (TG170) "moderate, small engineering fee". Aluminium, Rogers, PTFE, polyimide cost more | https://jlcpcb.com/blog/custom-pcb-cost |
| Special options combination | common combo (for example 1.6 mm, green, HASL, 1 oz) | uncommon combo (for example red, leaded HASL, 1 layer): "special process" charge, warning shown at order time | "In what cases" item 8 |
| Build time | standard | expedited: panel boards +$15.71 per design on top of the expedite fee. Orders over 0.5 m2 multiply the expedite fee | "In what cases" items 11, 12 |
| Quantity | breaks at 5, 10, 30, 50, 100 | see the 2-layer snapshot above. Fixed costs dominate small runs | `[3P]` |

### 2.3 Panelisation (fabrication side) `[JLC]`
Source: https://jlcpcb.com/capabilities/Capabilities (Outline section and FAQ).
- Methods: V-cut and mouse-bite (stamp-hole) panels, or routed single boards.
- V-cut: copper clearance >= 0.4 mm. Tolerance +/-0.4 mm. Panel 70x70 to 475x475 mm. Spacing between V-cuts >= 2 mm (3 recommended).
- Mouse bites: board spacing 1.6 or 2 mm. For JLCPCB SMT use 5 mm tooling edges, 2 mm tooling holes and 1 mm fiducials centred 3.85 mm from the panel edges. Tab width >= 4 mm (5 mm with mouse bites).
- General guidance: >= 2 mm board spacing, 5-8 mm handling rails.
- "Panel by JLCPCB" vs panel by customer: both exist. Panel by JLCPCB is mentioned in the blog (https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype) as the tool used for the V-cut test. Fee difference between the two is `[UNVERIFIED]`.
- Economic PCBA accepts single boards and mouse-bite panels only (max 250x250 mm). Standard also accepts V-cut. Standard PCBA needs edge rails and fiducials. JLCPCB's FAQ item 12 says "we'll add fiducial marks for SMT assembly", which conflicts with the capability table's "Necessary". Treat as: JLCPCB adds them, but panels must have rails.
- On Economic orders, boards are separated by routing with about 0.2 mm tolerance: keep traces and parts more than 0.3 mm from the board edge (faq-part-2 item 14).

### 2.4 Review-time surcharges to avoid (quick list)
Mismatch between the option picked on the order and the Gerbers triggers a supplement. Check: via size option, ENIG area, number of designs, V-cut spacing, slots, test points, thin-trace option, outline size.

## 3. PCBA cost drivers

### 3.1 Fee table (Economic vs Standard) `[JLC]`
Source: https://jlcpcb.com/help/article/pcb-assembly-price ("Last updated on Oct 22, 2026"). Re-read 2026-12-05. Same numbers appear on https://jlcpcb.com/solutions/pcb-prototype-assembly and https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype (Oct 13/14, 2026).

| Fee item | Economic PCBA | Standard PCBA |
|---|---|---|
| Setup fee (per order) | $8.18 | $25.56 single-side / $51.12 double-side |
| Extra panelised designs (> 1 design in the panel) | $8.18 x (designs - 1) | $25.56 x (designs - 1) single-side / $51.12 x (designs - 1) double-side |
| Stencil | $1.53 | $8.21 single-side / $16.42 double-side |
| Pre-reflow soldering | $0.016/joint (1 to 1,000,000 joints) | $0.016/joint (1 to 1,000,000 joints) |
| SMT assembly | $0.0016/joint (1 to 100,000 joints) | $0.0016/joint (1-50,000); $0.0013 (50,001-100,000); $0.0012 (100,001-1,000,000) |
| Manual (THT) assembly | $0.0164/joint (1-10,000); $0.015 (10,001-30,000); $0.012 (30,001-100,000) | same |
| Hand-soldering labour | $3.58 per order | $3.58 per order |
| Feeder loading | **$3.07 per unique Extended part.** Basic and Preferred Extended parts: $0 | **$1.53 per unique part, Basic or Extended** |
| Large size (board area > 650 cm2) | $57.46 | $57.46 |
| Packing | free | $0.50 + $0.00003 x PCB area (cm2) |
| X-ray inspection (per inspected component) | 1-10 pcs: $1.64 each; 11-50: $0.82; 51-200: $0.49; 201-500: $0.33; 501-1,000: $0.25; 1,001-3,000: $0.16; 3,001-99,999: $0.082 | same |
| Handling fee | n/a | >= $14.93: only when an order qualifies for both tiers, the Standard total must be at least $14.93 above Economic; any shortfall is added |
| Single-board assembly surcharge | n/a | $0.48 per board minimum SMT charge (bulk orders). If calculated assembly fee < $0.48 per board, the difference is charged. Panelising avoids it |
| Confirm Parts Placement (optional) | $0.45 | $0.45 |
| Stencil storage | n/a | $4.93 (keeps the stencil 3 months, per the blog) |
| Fixture storage | n/a | $4.93 |
| Fixture, standard rigid PCB | n/a | $8.21 per fixture: 1-29 pcs 2 fixtures = $16.42; 30-99: 3 = $24.63; 100-199: 5 = $41.04; 200-349: 10 = $82.09; 350-499: 15 = $123.13; 500-100,000: 20 = $164.18 |
| Fixture, flexible PCB | n/a | $24.63 per fixture, same ladder |

Open questions on this table:
- The page does not say when the "Pre-reflow soldering $0.016/joint" line applies or when the rigid-PCB fixture line applies. Neither shows in JLCPCB's worked examples. `[UNVERIFIED]`: do not assume they are charged on every order. Confirm on the quote. The analysing AI should look for them on the real quote breakdown.
- X-ray tiers say "Component Quantity". Settled by the 2026-12-07 quotes (5.6): the count is parts per board x boards for the whole order, billed at the rate of its tier, the whole count at that one rate.
- Older JLCPCB pages show stale numbers. https://jlcpcb.com/help/article/pcb-assembly-faqs (Sep 09, 2026) still says setup $8.00, stencil $1.50, SMT $0.0017/joint, hand labour $3.5, manual $0.0173/joint, and "$3 per extended component". Use the Oct 22, 2026 table above. The flex fixture figure on the capabilities page ($23.57) differs from the fee table ($24.63), same cause.

### 3.2 Economic vs Standard: eligibility `[JLC]`
Source: https://jlcpcb.com/capabilities/pcb-assembly-capabilities.

| Feature | Economic PCBA | Standard PCBA |
|---|---|---|
| Assembly sides | single-sided placement (SMT and through-hole) | single and double-sided |
| Layers | 2, 4, 6 | 1-32 |
| Thickness | 0.8-1.6 mm | no limit |
| Board size | single 10x10 to 470x500 mm; panel 10x10 to 250x250 mm | single 70x70 to 460x500 mm; panel 70x70 to 250x250 mm |
| Order volume | 2-50 pcs | 2-80,000 pcs |
| Delivery format | single PCB or mouse-bite panel | single, mouse-bite, V-cut |
| Stack-up | standard only | any |
| Gold fingers, castellated holes, edge plating | not supported | supported |
| Edge rails and fiducials | not necessary | necessary |
| Minimum package | 0402 | 01005 (0201 is stocked as Extended) |
| Minimum IC pin spacing | 0.4 mm | 0.35 mm |
| Minimum BGA spacing (centre to centre) | 0.5 mm | 0.3 mm on the capabilities page; 0.35 mm on the prototype-assembly page. Conflict between pages |
| Reflow profile | 255 +/- 5 C, not adjustable | 240 +/- 5 C |
| SPI (paste inspection) | no | yes |
| AOI, visual inspection | yes | yes |
| X-ray | yes, for certain parts such as BGA | same |
| Build time | 1-3 days | >= 4 days |

Economic PCBA spec table (thickness, colour, finish, quantity) as listed:
- 0.8 mm: green, HASL (lead-free or leaded), 2-30 pcs.
- 1.0 mm: green or black, HASL, 2-30 pcs.
- 1.2 mm: green or black, HASL, 2-30 pcs. A second row lists green HASL 1.2 mm at 2-50 pcs.
- 1.6 mm green: lead-free or leaded HASL, or ENIG, 2-50 pcs. 1.6 mm black: HASL, 2-50 pcs.
- 1.6 mm blue or purple: HASL, 5-30 pcs. 1.6 mm red or white: leaded HASL, 5-30 pcs.
- The table also lists 1.6 mm green ENIG at 2-30 pcs, which overlaps the 2-50 row. `[UNVERIFIED]` which applies.
- `[INF]` The cheapest Economic combination is 1.6 mm, green, HASL, 2 to 50 boards.

What forces Standard (summary, https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype, "Check Which Assembly Tier Your Design Needs"):
- Components on both sides.
- Packages below 0402 (0201).
- IC pitch < 0.4 mm or BGA pitch < 0.5 mm.
- More than 50 boards (30 for some combos).
- V-cut panels.
- Thickness outside 0.8-1.6 mm, or layer count other than 2/4/6.
- Gold fingers, castellated holes, edge plating.
- Special stack-ups, or a thickness/colour/finish combination outside the Economic list.
- **A part marked "Standard Only" on its part page** (many LGA and WLP sensors). `[INF]` from the part pages; the blog does not list this explicitly, but a part that cannot be assembled in Economic forces the order into Standard.
- Boards smaller than 70x70 mm must be panelised or given rails to reach 70x70 mm for Standard.

Economic never beats Standard on price for the same design: when both qualify, Standard is at least $14.93 higher (handling fee). Standard can be cheaper only when an order needs something Economic lacks, and then the comparison is moot. The blog shows a V-cut panel case where Standard became cheaper at about 30+ boards (loading 75 unique parts on Standard cost about $115 versus $132.01 for 43 Extended on Economic).

### 3.3 Basic, Preferred Extended and Extended parts `[JLC]`
Sources: https://jlcpcb.com/help/article/pcb-assembly-faqs (item 6, 7), https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype.
- **Basic:** common parts (chip resistors, capacitors and so on) pre-loaded on the pick-and-place machines. No labour cost on Economic. The FAQ states "698 kinds of basic components and 300k+ extended" (a Sep 2026 page; the mirror in section 7 holds fewer rows).
- **Preferred Extended** (formerly Basic): loaded by hand like Extended, but exempt from the feeder-loading fee on Economic PCBA.
- **Extended:** operator mounts feeders. $3.07 per unique part per order on Economic. On Standard: $1.53 per unique part whether Basic or Extended.
- The fee is per BOM line (part number) per order, independent of quantity. The blog's test board paid $132.01 for 43 Extended parts, which was 80% of its fixed cost, "more than sixteen times the setup fee", and the same again on the next revision.
- Package matters: a value can be Basic in 0402/0603 and Extended in 0201 or in a different voltage rating. Example from JLCPCB: 10 kOhm is Basic in 0402 (C25744) and 0603 (C25804), but the 0201 version (C4332048) is Extended and Standard-only.
- A single 0201 part moves the order to Standard.
- Parts with hand/odd handling: "Components cannot be put into the SMT machine directly and shall be manually placed (rough surface, high height, nozzle cannot suck)" (faq-part-2 item 12). Odd tall or rough-surfaced parts add manual work.
- Third-party observation (`[3P]` https://note.com/fota_effects/n/nd39854c588cd, Oct 16, 2026): filtering the library by "Basic" hides some free-tier values that appear only under "Preferred/Promotional Extended". For 1% resistors the free tier included 117 values in 0603 and 97 in 0805. Always check the quote's feeder-loading line.

### 3.4 Sides, THT, fine pitch, X-ray
- **One vs two sides** `[JLC]` (https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype): a second populated side means a second paste/place/reflow pass, with its own stencil. JLCPCB offers double-sided placement only on Standard. A through-hole part placed on the bottom side counts as a second side. Attrition is calculated per side, so a part on both sides carries two allowances. JLCPCB's advice is to quote a slightly larger single-sided version first.
- **Cost of double-sided on Standard** `[INF]` from the fee table: setup +$25.56 and stencil +$8.21, which is +$33.77 per order, plus more joints.
- **THT / manual** `[JLC]`: both tiers accept through-hole parts that are marked for THT or wave soldering in the library. Cost $0.0164 per joint plus $3.58 labour per order, no feeder loading fee, and about +1 day build time. JLCPCB's example: a 20-pin header on 5 boards adds about $5. Shell tabs of USB-C receptacles count as joints. `[INF]` At prototype volumes THT is cheap per joint. The big risks are bottom-side THT (double-sided) and added days.
- **Stacked or manual-extra parts** `[JLC]`: wires soldered to the PCB, a DIP IC in a DIP socket, and similar: "normally a small additional charge" for manual work (capabilities FAQ).
- **BGA / QFN / LGA / WLCSP** `[JLC]`: supported. X-ray is "a required quality control step", applied automatically when the system detects a hidden-joint part (https://jlcpcb.com/capabilities/pcb-assembly-capabilities), billed per inspected component at the tiers in 3.1 (https://jlcpcb.com/help/article/pcb-assembly-price). The detection is per part number: the part page carries `xrayFlag` in its data ("X-ray Inspection: Required" when set), and it matched the navigator-usb quote 5 for 5 (5.6). It is not the package: most QFN, DFN and SON parts have no flag. Variants differ (ESP32-S3-WROOM-1-N8R8 C2913201 no flag, N16R8 C2913202 flagged). JLC says the system "cannot guarantee 100% accurate identification" and takes extra X-ray requests in the order remarks (https://jlcpcb.com/help/article/x-ray-inspection-report-interpretation-guide), so the quote is final.
- **Fine-pitch** `[JLC]`: Economic needs IC pitch >= 0.4 mm and BGA pitch >= 0.5 mm. Standard goes to 0.35 mm IC and 0.3-0.35 mm BGA (pages conflict).
- **0201/01005** `[JLC]`: Standard only. JLCPCB recommends evaluating a step stencil for 01005 and for mixed very different package sizes (capabilities FAQ). `[INF]` A step stencil is a possible extra cost. The stencil extra-cost article lists electro-polishing +$7.25, special thickness, more than 5,000 apertures +$1.5 per 1000, and irregular apertures >= $7.5, but these refer to standalone stencil orders. Whether they apply inside PCBA is `[UNVERIFIED]`.
- **Component spacing / orientation** `[JLC]` (https://jlcpcb.com/help/article/advice-for-bom-and-cpl-files-preparation): minimum 0.2 mm between any two different designators in the CPL. At most 200 designators per BOM line. BOM and CPL designators must match exactly (case-sensitive). Mixed Top/Bottom in one CPL file.
- **Rotation / polarity** `[JLC]`: zero orientation must match the tape-and-reel orientation (faq-part-2 item 3). JLCPCB engineers judge polarity from the silkscreen. If silkscreen is missing or conflicts with the CPL, they follow the silkscreen or email, and an overnight query can cost a day. "Confirm Parts Placement" ($0.45) lets you review the production file before assembly.
- **Programming** `[JLC]`: partial support for pre-programming MCUs on Standard orders (customer supplies hex or bin, interface, board picture, and engineering evaluates). Not relevant to cost unless requested.

### 3.5 Parts that cause extra fees (watchlist)
- Extended parts (Economic $3.07 each; Standard $1.53 like Basic).
- "Standard Only" parts: force Standard.
- Parts with hidden joints (BGA, QFN, LGA, WLCSP): X-ray $0.082 to $1.64 each depending on tier.
- THT or manual parts: $0.0164 per joint plus $3.58 per order.
- Out-of-stock or non-library parts: global sourcing (MOQ, attrition, 9-20 business days).
- Connectors, switches, fuses, batteries via global sourcing: possible $20 per kind inspection and 3C fees. Relays, filters and modules: 3% to 30% customs.
- Loose (non-reel) parts via global sourcing: $0.017 per pin up to 5 pins, maximum $0.078.

## 4. Design-for-cost checklist for the analysing AI

How to read each item:
- **Check** = what to look for in the BOM, CPL or layout.
- **Saves** = mechanism and rough size, with the number's source.
- **Risk** = trade-offs.

Fee values used (all `[JLC]`, section 3.1): Standard loading $1.53 per unique part; Economic Extended loading $3.07 per unique Extended part; Standard double-sided delta +$33.77 per order (setup +$25.56, stencil +$8.21, `[INF]`); SMT joint $0.0016; THT joint $0.0164 + $3.58 per order.
When any part is "Standard Only", apply the **Standard** value first, and show the Economic value only if a redesign makes Economic possible.

### A. BOM line consolidation (highest leverage for a prototype)
Every unique part number costs $1.53 on Standard (any library type) and $3.07 on Economic if Extended. The fee is per order, not per quantity. A line with 1 placement costs as much as a line with 100.

| # | Check | Saves | Risk / trade-off |
|---|---|---|---|
| A1 | **Same resistance in several packages** (for example 10k in 0402 and 0603). Group the BOM by value; flag any value with more than one package. Move all to one package. | Each removed line = $1.53 per order on Standard. JLCPCB's own advice: "reduce unique part numbers, not just part count" (https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype) | 0402 is the practical floor for Economic; Standard allows 0201 but 0201 is Extended only. Pick one package for all passives (`house.parts.passive_package` in profile.toml) and a second size only where power, voltage or room forces it (0402 is typically 62.5 mW per the library data, `[3P]` mirror in section 7). |
| A2 | **Many resistor values that do not need to differ.** Pull-ups/pull-downs on enable or GPIO, LED series resistors, strap resistors, ID pins. Collapse to one value (for example all 10k). | $1.53 per removed value on Standard | JLCPCB's blog: I2C pull-ups and reset delay circuits are the exceptions. "Leave calculated values alone: regulator feedback dividers, filter and timing components, current-sense resistors" (same blog). |
| A3 | **Mixed tolerances of the same value** (1% and 5%). Use the 1% part everywhere if it is stocked. | one line per merged pair, $1.53 on Standard | none electrically. Check that the 1% part is in the free tier (see section 7) |
| A4 | **Mixed 100 nF variants** (different voltage rating or make). Example in the library data: 100 nF 0402 X7R exists as C1525 (16 V) and C307331 (50 V), both Basic (`[3P]` mirror in section 7). Use only one. | $1.53 per line on Standard | bias-derating: check DC-bias effective capacitance at the rail (see A6) |
| A5 | **Capacitor values close to each other** (for example 4.7 uF + 10 uF + 12 uF bulk). Map to one value, or use two standard values in parallel. | each line removed = $1.53. Extra placement costs 2 joints x $0.0016 = $0.0032 per board, plus the part price | **[ENG]** parallel caps change ESR and ESL, need layout area, and add placement count (reliability). Never replace a calculated filter, loop-compensation or timing cap this way. |
| A6 | **Capacitor derating** when merging: MLCC X5R/X7R lose capacitance with DC bias, and small packages with low voltage ratings lose the most. | none; this is the safety check on A5 and A7 | `[ENG]`. In the free-tier snapshot, 10 uF in 0402 is only rated 6.3 V (X5R) and 0603 10 uF is 10 V or 25 V, so a 3.3 V or 5 V rail with 10 uF may need 0603 or larger. |
| A7 | **Capacitor packages**: one package, `house.parts.passive_package` (0603), for every value; 0402 only where the room forces it, and then for that value everywhere. | each package-merge that removes a unique line saves $1.53 | 0603 also avoids the voltage-limited 0402 high-value caps (A6) |
| A8 | **Duplicate ferrites, diodes, LEDs, connectors, ESD parts** with equivalent function. | $1.53 per line | check electrical equivalence |
| A9 | **Same function in two part numbers** (for example two different transceivers on two identical buses). Use the same part number on both. | $1.53 per line, plus one fewer MOQ | none |
| A10 | **Count unique lines** in the BOM and rank: ICs and connectors cannot be merged; passives are where all savings are. Target a BOM of about 30 to 40 unique lines instead of 60+. | 20 fewer lines = $30.60 on Standard (`[INF]` 20 x $1.53) | the effort goes into schematic review, not layout |

### B. Library type and tier
| # | Check | Saves | Risk |
|---|---|---|---|
| B1 | Which tier will the order take? Look at every IC's "PCBA Type" on its part page. Any "Standard Only" part means Standard. | Knowing this sets which fee column applies (A-section values). | none |
| B2 | Standard-only parts that have an Economic-capable equivalent. Many LGA and WLP sensors are Standard-only while a close equivalent is Economic-capable: check each part page. If the project could drop to Economic: setup $25.56 to $8.18 (saves $17.38), stencil $8.21 to $1.53 (saves $6.68), but each unique Extended part costs $3.07 instead of $1.53. | Break-even `[INF]`: if Extended lines are E and Basic/Preferred lines are B, Standard loading = 1.53 x (E+B); Economic loading = 3.07 x E. Economic wins on loading only when 3.07 x E < 1.53 x (E+B). | When a fixed part is Standard-only, Economic is not available: say so and do not push Economic. Also Economic limits: 2-6 layers, single-sided, no V-cut, 0.4 mm IC pitch. |
| B3 | Replace Extended passives with Basic or Preferred equivalents. | $0 on Standard (loading is the same for Basic and Extended). On Economic, saves $3.07 per line. | On Standard the benefit is only price, stock and lead-time. Do not spend effort here if the order is Standard. |
| B4 | Prefer parts with deep stock in the JLC library, flagged in-stock. | avoids global sourcing (9-20 business days, MOQ, no cancel) | check each IC's JLCPCB stock on the quote page. LCSC stock is not JLC stock: read the JLC part page. |
| B5 | Avoid 0201 and 01005 unless needed. | 0201 is Extended and Standard-only; Standard already applies, so the main cost is stencil quality risk | JLCPCB recommends a step stencil for mixed very small sizes |

### C. Assembly sides and process
| # | Check | Saves | Risk |
|---|---|---|---|
| C1 | **Single-sided assembly.** Put all SMT parts on one side. Check THT parts on the bottom too (they count). | +$33.77 per order avoided (setup +$25.56, stencil +$8.21, `[INF]`), plus fewer joints and a shorter build | Board area grows. JLCPCB's advice: quote a slightly larger single-sided version first; on small boards the extra area often costs less (https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype). Board must still meet the 100x100 mm cheap tier if possible. |
| C2 | **Avoid THT** where an SMD part exists: pin headers, USB-C, terminal blocks, board-to-board. | THT joint $0.0164 plus $3.58 per order. For 40 THT joints on 5 boards, `[INF]`: 40 x 5 x 0.0164 + 3.58 = $6.86 | cable-strain parts (PWM connectors, power) may need THT for strength. JLCPCB says SMD pads under repeated stress can lift. The cost is small; the real risk is bottom-side THT turning the order double-sided and adding about 1 day. |
| C3 | Leave hand-soldered parts (large connectors, odd parts) **unselected** and solder by hand. | removes their joints, any manual fee and possible sourcing issues | labour on your side; do not do this for WLCSP, LGA or QFN parts |
| C4 | X-ray parts: count the parts whose part page has the X-ray flag (`jlc_cost` reads it), not the BGA, QFN or LGA packages. | each inspected part costs $0.82 to $1.64 at 5 to 50 boards `[INF]`. 5 flagged parts x 5 boards = 25 placements, about $20.50 at the $0.82 tier. | mostly unavoidable for the IMUs and magnetometers. When two parts do the same job, pick the one without the flag; an unflagged QFN costs no more than a SOIC |
| C5 | Min 0.2 mm between parts, no overlaps, designators BOM = CPL, rotations verified. | avoids a review hold: a query can cost a day. "Confirm Parts Placement" is $0.45 | none |
| C6 | Vias in SMD pads: avoid unless needed. If needed (QFN-80 EP thermal vias, WLCSP fan-out), use filled/capped vias or accept solder wicking. | tented vias are free. POFV (epoxy-filled and capped) costs about $20 on 4 layers (`[3P]` doc, 2026-09-14) and is included on 6+ layers. | for the QFN exposed pad, thermal vias with a small drill (0.2-0.3 mm) in the pad are common; they may wick solder. `[ENG]`: tent or plug, or use the finish and the stencil aperture tricks recommended by the library footprint. |

### D. Fabrication options
| # | Check | Saves | Risk |
|---|---|---|---|
| D1 | **Board size <= 100x100 mm** per board. For Standard assembly, the board must be >= 70x70 mm or panelised with rails. | promo pricing ($2 for 2L; $7 for 4L at 5 pcs, `[3P]`). Larger sizes "increase raw material and processing costs" | A very dense 100x100 board may need more layers or tighter rules |
| D2 | **Layer count.** Use the minimum that routes. Compare 4L and 6L: JLCPCB advertises 6-8 layers "from $2.00" only for 50x50 mm, 5 pcs. | 4L promo exists up to 100x100 mm. Per-layer price delta is `[UNVERIFIED]`; read it from the quote. | Do not force 2 layers with many 0.2 mm vias or thin traces: the thin-trace surcharge (+20% at 3.0-3.5 mil on 4-8 layers) can cost more |
| D3 | **Thickness 1.6 mm, outer copper 1 oz, inner 0.5 oz.** | avoids special-process and plating surcharges | thin boards (0.8-1.0 mm) are still fine for Economic but not needed here |
| D4 | **Surface finish:** OSP (free) or HASL for fabrication. Use ENIG only if required. | ENIG is about $20 per m2 (JLC) or about +$16.60 to +$16.80 per small order (`[3P]`); ENIG area > 30% adds a fee. | `[JLC]` BGA pad 0.2-0.25 mm needs ENIG. Fine-pitch QFN and WLCSP parts benefit from a flat finish: OSP is flat and free, ENIG is flatter. HASL is uneven for fine pitch. For a WLCSP the library guidance is `[UNVERIFIED]`: ask JLCPCB support or check the part's datasheet land pattern. OSP shelf life about 3 months and limited reflow cycles. |
| D5 | **Relax trace/space to >= 5/5 mil (2L) or >= 4/4 mil (4L); avoid 3.0-3.5 mil.** | avoids +20% (4-8 layers) | A 0.4 mm pitch QFN or a WLCSP may force fine fan-out locally; keep the fine geometry local, not board-wide. Note JLCPCB lists 3 mil as acceptable in BGA fan-outs; the surcharge rule applies to "trace width or spacing of multi-layer boards 3.0-3.5 mil". Check at review whether a local fan-out triggers it. `[UNVERIFIED]` |
| D6 | **Via size:** use >= 0.3 mm holes where possible. If 0.2 mm is needed, use 0.2 mm hole with >= 0.45 mm via diameter. Select the matching "via size" option on the order form. | holes < 0.3 mm or via diameter < 0.45 mm with 0.2/0.25 mm holes cost extra (capabilities page). The blog says 0.2 mm (0.45 mm pad) is supported on 4+ layers without micro-via premium. The two JLC statements are not identical. | mismatch between the selected option and the Gerbers produces a supplement at review |
| D7 | **No impedance control** unless needed. | removes special stack-up and test charges (fee amount `[UNVERIFIED]`) | `[ENG]` USB full-speed (12 Mbps), CAN FD at 8 Mbps over short stubs and SPI to a module normally do not require a controlled-impedance stack-up. If controlled impedance is wanted, use JLC04161H-7628, the stack-up `[3P]` reported as lowest cost. |
| D8 | **No castellated holes, edge plating, gold fingers, slots, rounded-corner exceptions.** | these force Standard and add fees (edge plating about +$50 `[3P]`) | a castellated module soldered onto the board does not require the board itself to have castellations |
| D9 | **Green solder mask, white silkscreen, no special markings.** | other colours: small surcharge, and black or white need a 0.13 mm mask bridge | pick a colour only if it matters |
| D10 | **No expedited build** unless needed. | expedite fees are added; panel boards pay +$15.71 per design on top | schedule |
| D11 | **No routing-heavy outline**: simple rectangle, fewer slots. | avoids routing fee when slot path >= 80 or 120 m/m2 | mounting needs |

### E. Panelisation and quantity
| # | Check | Saves | Risk |
|---|---|---|---|
| E1 | Do not panelise a single design for 5 to 10 boards. A panel adds panel fees on PCBA (Standard: $25.56 x (designs - 1) per extra design in the panel, and a different-designs fee on PCB). Whether the same design repeated N times in a panel counts as one design is `[UNVERIFIED]` (see https://jlcpcb.com/help/article/different-design-in-your-pcb-files, not opened). | the single-board assembly surcharge ($0.48 per board minimum) only bites when joints per board < 300 (`[INF]` 0.48 / 0.0016). Most assembled boards have more joints and avoid it. | a panel may be needed for boards < 70x70 mm on Standard |
| E2 | If a panel is needed: mouse-bite panels are fine on both tiers. V-cut is Standard only and panels with V-cut for boards smaller than 15 mm carry an extra fee. | | edge rails 5 mm, tooling holes, fiducials per 2.3 |
| E3 | **Quantity sweet spot.** Fixed costs (setup, stencil, loading, programming) are paid once. Example from JLCPCB's blog (Economic, 140x75 mm, 4 layers, 75 BOM lines, Oct 2026; totals include PCB, assembly and parts, excluding shipping): 2 pcs $280.97 ($140.49 each); 5 pcs $474.83 ($94.97); 10 pcs $593.66 ($59.37); 20 pcs $992.49 ($49.62); 50 pcs $1,867.77 ($37.36). | Going from 5 to 10 boards cut cost per board by 37% in that example. | Higher quantity raises the Brazilian import value and the X-ray count (it scales with boards). Choose the quantity you will really use for the next two spins. |
| E4 | Order spare boards in the first order rather than a second order later. | avoids paying setup, stencil and loading again. JLCPCB's advice (blog): adding boards now usually costs less than a second order | |
| E5 | **Stencil reuse on Standard:** pay $4.93 to store the stencil for a repeat build (3 months). | saves $8.21 on a repeat with an unchanged layout | any layout change invalidates it |

### F. Shipping and taxes (Brazil)
| # | Check | Saves | Risk |
|---|---|---|---|
| F1 | Ship only what you need. Value declared drives II 60% + ICMS 17-20% (`[INF]` x1.93-2.00). Prefer a smaller board count and an economical shipping method when schedule allows. | each $100 shipped costs about $193-$200 landed | the shipping carrier may add a courier clearance fee. `[UNVERIFIED]` |
| F2 | Compare shipping options on the quote page for the real weight. | the quote shows all options | |
| F3 | Provide the CPF or CNPJ at checkout so clearance is not held. | avoids delay | |

## 5. Worked cost model

All fee constants are `[JLC]` from section 3.1 (Oct 22, 2026 table) as the quotes of 5.6 billed them. Component prices are not in the formula: they are most of the price, so take them from the BOM tool export (`jlc_cost --bom`). Shipping and taxes are not modelled. PCB fabrication is a separate quote term.

### 5.1 Inputs
- `N` = number of assembled boards (PCBA quantity).
- `U` = unique BOM lines that are placed (count each distinct LCSC part number once, any package).
- `E` = unique Extended lines (excluding Preferred Extended).
- `J` = SMT solder joints per board (sum of pins of all SMT parts; count thermal pads and shield tabs as the quote does).
- `T` = THT joints per board (0 if none).
- `X` = parts per board whose JLC part page has the X-ray flag.
- `S` = 1 or 2 populated sides.
- `A` = board area in cm2.
- `P` = 1 if the order has a Standard-only part or other Standard trigger, otherwise 0.

### 5.2 Formula for Standard PCBA (use when P = 1)
```
setup     = 25.75 if S == 1 else 51.50        # page: 25.56 / 51.12, the quotes billed 0.7 % more (5.6)
stencil   = 8.27  if S == 1 else 16.54        # page: 8.21 / 16.42
loading   = 1.55 * U                          # page: 1.53
smt       = 0.0016 * 1.22 * J * N             # 0.0013 / 0.0012 above 50k / 100k joints; the 1.22 only fits the quotes (5.6)
tht       = (0.0164 * T * N + 3.58) if T > 0 else 0
xray_n    = X * N
xray      = xray_n * rate(xray_n)             # rate: 1.65 (1-10), 0.83 (11-50), 0.49 (51-200), 0.33 (201-500), 0.25 (501-1000), 0.16 (1001-3000), 0.082 (3001+)   [whole count billed at the tier rate, 5.6]
packing   = 0.50 + 0.00003 * A
min_sur   = max(0, 0.48 * N - smt)            # per-board minimum SMT charge
confirm   = 0.45                              # optional: only when ticked, the quotes have no such line
assembly_fees = setup + stencil + loading + smt + tht + xray + packing + min_sur + confirm
```
Not in the formula because their trigger is unclear (`[UNVERIFIED]`): "pre-reflow soldering $0.016/joint", "fixture" ($16.42 for 1-29 pcs if charged), "handling fee" (only when an order also qualifies for Economic), "stencil storage" $4.93 (optional), "large size" $57.46 (area > 650 cm2).

### 5.3 Formula for Economic PCBA (use only when P = 0)
```
assembly_fees = 8.18 + 1.53 + 3.07 * E + 0.0016 * J * N + tht + xray + 0.45
# Basic and Preferred Extended lines add nothing. Valid for N <= 50 (<= 30 for some thickness/colour/finish combos),
# single-sided, 2/4/6 layers, 0402 or larger, IC pitch >= 0.4 mm, BGA pitch >= 0.5 mm.
```

### 5.4 Illustrative example (assumed numbers, not a real board)
Assumptions: Standard, single-sided, N = 5, U = 60, J = 450, T = 0, X = 5, A = 60 cm2.

| Line | Amount | Basis |
|---|---|---|
| Setup | $25.56 | table |
| Stencil | $8.21 | table |
| Feeder loading, 60 lines x $1.53 | $91.80 | table |
| SMT joints, 450 x 5 x $0.0016 | $3.60 | table |
| X-ray, 25 placements x $0.82 | $20.50 | `[INF]` tier rate |
| Packing | $0.50 | table |
| Confirm Parts Placement | $0.45 | table |
| **Total assembly fees (excluding components)** | **$150.62** | |

Sensitivity of that example (`[INF]`, same constants):

| Change | New total | Delta |
|---|---|---|
| U from 60 to 40 lines | $120.02 | -$30.60 |
| Double-sided (S = 2, J = 700) | $186.39 | +$35.77 (setup +$25.56, stencil +$8.21, joints +$2.00) |
| 40 THT joints per board added | $157.48 | +$6.86 |
| N = 10 (everything else the same) | $174.72 | +$24.10. Cost per board falls from $30.12 to $17.47 |
| N = 50 | $245.02 | cost per board $4.90 |
| X-ray part count from 5 to 3 per board (15 placements x $0.82 = $12.30 instead of $20.50) | $142.42 | -$8.20 |

Reference only (an Economic order with E = 12 Extended lines, N = 5, J = 450, 0 THT, no X-ray): 8.18 + 1.53 + 3.07 x 12 + 3.60 + 0.45 = $50.60. The gap is why one Standard-only part matters: setup+stencil is $33.77 vs $9.71, and loading charges every line.

### 5.5 What to add from the quote
- Components: BOM line price x (qty x N + attrition, or minimum assembly qty). Take the sum from the BOM tool export, which matches the quote's Components line to the cent (5.6). Include global-sourcing lines.
- PCB fab: from the quote (5 pcs minimum).
- Shipping: from the quote. Brazil landed multiplier x1.93 to x2.00 on the declared value `[INF]`.

### 5.6 Calibration: two navigator-usb quotes, 2026-12-07 `[QUOTE]`
Standard PCBA, 10 boards, two sides, 32 x 55 mm, 4 layers, ENIG. Charge Details of the two quotes (the screenshots
and the BOM tool export are the user's), the model of 5.2 with the profile values, and the delta:

| Line | Quote 1 | Quote 2 | Model | Note |
|---|---|---|---|---|
| PCB | 14.00 | 14.00 | not modelled | "Special Offer", via covering 0.00; give it with `--pcb` |
| Setup | 51.50 | 51.50 | 51.50 | 2 x 25.75; the page says 25.56 |
| Stencil | 16.54 | 16.54 | 16.54 | 2 x 8.27; the page says 8.21 |
| Panel, Large size | 0.00 | 0.00 | 0 | no rails fee on a board under 70 x 70 mm |
| Components (44 items) | 204.94 | 187.62 | from `--bom` | quote 2 = the sum of the export's 44 lines to the cent |
| Feeder loading | 68.20 | 68.20 | 68.20 | 44 x 1.55: every line, Basic and Extended; no Extended fee |
| SMT assembly | 8.00 | 8.21 | 8.12 | 416 pads x 10 boards x 0.0016 would be 6.66; see below |
| X-ray | 41.50 | 41.50 | 41.50 | 50 parts x 0.83, so 5 parts per board: the 5 with the X-ray flag. The footprint guess was 10 (49.00) |
| Packaging | 0.51 | 0.51 | 0.50 | |
| **PCBA** | **391.19** | **374.08** | 373.98 | within 0.1 % when given the quote's components |

What the quotes settle:
- **The fee-only estimate** printed $191.47 for 10 boards and read as the order price. It was $186.46 of fees (quote 2
  without components) plus $187.62 of parts plus $14.00 of PCB. The fee model itself was within 2.7 % of the fees;
  the 5.01 net error was X-ray +7.50 (guess of 10 parts, not 5), SMT -1.55, loading -0.88, setup and stencil -0.50
  and Confirm Parts Placement +0.45, which the quotes don't carry.
- **Components** need the BOM export. The export's header total (188.79) is 1.17 above its own 44 lines: the CAN
  line, which also carries the I2C connector (same LCSC part, the I2C row reads "Unconfirmed"), counted twice. The
  quote charged 187.62. Attrition and minimum quantities were 3.95 of it (passives +10 to +30 pieces, most ICs +0).
- **Quote 1 vs 2:** components differ by 17.32 and SMT by 0.21, everything else is equal. So the BOM matched
  differently (another part or price on some lines, with about 13 fewer joints per board in quote 1); the files
  don't say which. Compare the BOM exports of the two to find out.
- **X-ray tiers** bill the whole count at one rate: 50 x 0.83 = 41.50 where tier by tier is 49.70.
- **SMT** is 5000 joints in quote 1 (8.00) and 5130 in quote 2 (8.21) at 0.0016, against 4160 pads. The ratio 1.22
  is only a fit. `[UNVERIFIED]` how JLC counts joints, and whether 8.00 is a minimum.
- **Which 5 parts JLC X-rays:** the 5 whose part page has `xrayFlag` true (checked 2026-12-07): BMI270 C2836813,
  LSM6DSV16X C5267406, BMP581 C5362283, QMC6309 C5439871, MMC5603NJ C404328. The other hidden-joint parts have it
  false: RP2354A C41378174 (QFN-60), MCP2518FD C621395 (DFN-14), TCAN1044 C5215851 (SON-8), TPS2121 C485916 (VQFN),
  IIS2MDC C2655002 (LGA-12).

## 6. Input the analysing AI should request, and the output it should produce

### 6.1 Ask for
1. **BOM CSV** with columns `Designator, Quantity, Value/Comment, Footprint/Package, Manufacturer, MPN, LCSC Part # (C-number), Tolerance, Voltage rating, Dielectric (X5R/X7R/C0G), Power rating, Side (Top/Bottom), Populate Y/N, DNP flag`. JLCPCB's own BOM format is `Comment, Designator, Footprint, JLCPCB Part #` (https://jlcpcb.com/help/article/bill-of-materials-for-pcb-assembly). Each line must have 200 or fewer designators.
2. **CPL / pick-and-place CSV**: `Designator, Mid X, Mid Y, Rotation, Layer` (mm, degrees counter-clockwise, Top/Bottom) (https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly).
3. **Gerbers and drill files** or at least: board outline dimensions, layer count, stack-up, thickness, copper weights, min trace/space, min via drill and pad, via-in-pad locations, finish requested, soldermask colour, any castellations/slots/gold fingers/edge plating.
4. **Quantity** to order now, and the planned quantity for the next two spins.
5. **Destination** (Brazil: state for ICMS rate, buyer is PF or PJ) and whether the schedule allows economical shipping.
6. **Decision constraints**: parts that cannot change (the MCU, sensors, modules the design is built around) and rules that must hold (for example 4 layers, single-sided, area limit).
7. **Live quote breakdown** if available (the AI cannot read JS pages): line items from the quote page's Charge Details, including feeder-loading, X-ray, pre-reflow, fixture and handling lines. This resolves the `[UNVERIFIED]` items in 3.1.

### 6.2 Run these computations
- Count unique LCSC part numbers `U`, by library type (Basic / Preferred Extended / Extended) and by "PCBA Type" (Economic and Standard vs Standard Only). Use the library lookups, not memory.
- Group passives by (value, package, tolerance, voltage, dielectric) and list near-duplicates and mixed packages.
- Count joints `J` (SMT and THT), hidden-joint parts `X`, sides `S`, area `A`, and detect 0201, fine-pitch and via-in-pad.
- Evaluate section 5 formulas for the current design and for each proposed change.

### 6.3 Suggested output format
1. **Summary table:** current estimate vs proposed estimate (assembly fees, PCB fab, parts, shipping and landed).
2. **Ranked change list**, each row: `ID | change | BOM lines or layout items affected | saves $ (formula and inputs) | risk | confidence | requires re-spin of layout? (Y/N)`.
3. **BOM consolidation table:** old LCSC part, new LCSC part, designators affected, electrical check done (tolerance, voltage, derating).
4. **Items that must stay** (with the reason), for example Standard-only mags.
5. **Open questions** that need the live quote.
6. A **JSON block** of the numbers used, so the result can be re-checked (see 6.4).

### 6.4 Machine-readable fee constants (all `[JLC]`, 2026-12-05, source https://jlcpcb.com/help/article/pcb-assembly-price)
```json
{
  "date_checked": "2026-12-05",
  "currency": "USD",
  "economic": {
    "setup": 8.18, "stencil": 1.53, "feeder_loading_per_unique_extended": 3.07,
    "feeder_loading_basic_or_preferred": 0.0, "smt_joint": 0.0016, "manual_joint": 0.0164,
    "hand_soldering_labour_per_order": 3.58, "confirm_parts_placement": 0.45,
    "panel_extra_design": 8.18, "large_size_over_650cm2": 57.46,
    "qty_range": [2, 50], "layers": [2, 4, 6], "min_package": "0402",
    "min_ic_pitch_mm": 0.4, "min_bga_pitch_mm": 0.5, "sides": 1, "thickness_mm": [0.8, 1.6]
  },
  "standard": {
    "setup_single": 25.56, "setup_double": 51.12, "stencil_single": 8.21, "stencil_double": 16.42,
    "feeder_loading_per_unique_any": 1.53, "smt_joint": [[50000, 0.0016], [100000, 0.0013], [1000000, 0.0012]],
    "manual_joint": 0.0164, "hand_soldering_labour_per_order": 3.58, "packing": "0.50 + 0.00003*area_cm2",
    "min_smt_charge_per_board": 0.48, "handling_fee_min_when_both_tiers_possible": 14.93,
    "stencil_storage": 4.93, "confirm_parts_placement": 0.45,
    "qty_range": [2, 80000], "min_board_mm": [70, 70], "min_package": "01005",
    "min_ic_pitch_mm": 0.35
  },
  "xray_per_component": [[10, 1.64], [50, 0.82], [200, 0.49], [500, 0.33], [1000, 0.25], [3000, 0.16], [99999, 0.082]],
  "brazil_import": { "II_rate": 0.60, "icms_rate_range": [0.17, 0.20], "landed_multiplier_range": [1.928, 2.0] }
}
```

## 7. Appendix: free-tier passive lists (third-party snapshot, indicative)

Source: https://cdfer.github.io/jlcpcb-parts-database/jlcpcb-components-basic-preferred.csv, a third-party mirror of JLCPCB's Basic and Preferred parts (downloaded 2026-12-05; newest row fetched 2026-11-20). It holds 1,588 rows (352 Basic, 1,236 Preferred), fewer than the 698 Basic JLCPCB claims on its FAQ, so it is **incomplete or partial**. Use it for ideas only and confirm each C-number on the JLCPCB quote page. `B` = Basic, `P` = Preferred Extended. Both are free of loading fee on Economic. Both cost $1.53 on Standard like any other line. A copy of the CSV is in `src/basic_preferred.csv` next to this file.

Library data (`[3P]` mirror) for common passives: most 0402/0603/0805 chip resistors and capacitors show minimum assembly quantity 20 and attrition 10. The 0402 resistors sampled show 62.5 mW and 50 V maximum. 27 Ohm 1% (common for USB series resistors) is **not** in the 0402 snapshot; it appears as Preferred in 0603 (C25190) and 0805 (C17594). 5.1 kOhm (USB-C CC), 4.7 kOhm, 1.5 kOhm are Basic in 0402, 0603 and 0805.

### 7.1 0402 chip resistors, 1% (57 values)

0Ω C17168 (B); 1Ω C25086 (P); 10Ω C25077 (B); 22Ω C25092 (B); 33Ω C25105 (B); 47Ω C25118 (P); 49.9Ω C25120 (B); 51Ω C25125 (P); 75Ω C25133 (P); 100Ω C25076 (B); 120Ω C25079 (B); 150Ω C25082 (P); 200Ω C25087 (B); 220Ω C25091 (B); 300Ω C25102 (P); 330Ω C25104 (B); 470Ω C25117 (B); 510Ω C25123 (B); 1kΩ C11702 (B); 1.2kΩ C25862 (P); 1.5kΩ C25867 (B); 2kΩ C4109 (B); 2.2kΩ C25879 (B); 2.4kΩ C25882 (P); 3.3kΩ C25890 (B); 3.9kΩ C51721 (P); 4.7kΩ C25900 (B); 5.1kΩ C25905 (B); 5.6kΩ C25908 (P); 6.8kΩ C25917 (P); 7.5kΩ C25918 (P); 8.2kΩ C25924 (P); 10kΩ C25744 (B); 12kΩ C25752 (B); 15kΩ C25756 (B); 18kΩ C25762 (P); 20kΩ C25765 (B); 22kΩ C25768 (B); 24kΩ C25769 (P); 27kΩ C25771 (P); 33kΩ C25779 (B); 39kΩ C25783 (P); 47kΩ C25792 (B); 49.9kΩ C25897 (P); 51kΩ C25794 (B); 56kΩ C25796 (P); 68kΩ C36871 (P); 75kΩ C25798 (P); 100kΩ C25741 (B); 120kΩ C25750 (P); 150kΩ C25755 (P); 200kΩ C25764 (B); 220kΩ C25767 (P); 300kΩ C25774 (P); 330kΩ C25778 (P); 470kΩ C25790 (P); 1MΩ C26083 (B)

### 7.2 0402 MLCC (39 entries): value / voltage / dielectric / tolerance, C-number (B or P)

1pF/50V/C0G/None C1550 (P); 1.5pF/50V/C0G/None C1552 (P); 2.2pF/50V/C0G/None C1559 (P); 2.7pF/50V/C0G/None C1561 (P); 3.3pF/50V/C0G/None C1565 (P); 4.7pF/50V/C0G/None C1569 (P); 6pF/50V/C0G/None C30274 (P); 6.8pF/50V/C0G/None C1576 (P); 10pF/50V/C0G/±5% C32949 (B); 12pF/50V/C0G/±5% C1547 (B); 15pF/50V/C0G/±5% C1548 (B); 18pF/50V/C0G/±5% C1549 (B); 20pF/50V/C0G/±5% C1554 (B); 22pF/50V/C0G/±5% C1555 (B); 27pF/50V/C0G/±5% C1557 (P); 30pF/50V/C0G/±5% C1570 (P); 33pF/50V/C0G/±5% C1562 (B); 47pF/50V/C0G/±5% C1567 (B); 68pF/50V/C0G/±5% C14441 (P); 100pF/50V/C0G/±5% C1546 (B); 150pF/50V/X7R/±10% C1527 (P); 220pF/50V/X7R/±10% C1530 (B); 330pF/50V/C0G/±5% C13533 (P); 470pF/50V/X7R/±10% C1537 (P); 1nF/50V/X7R/±10% C1523 (B); 2.2nF/50V/X7R/±10% C1531 (P); 3.3nF/50V/X7R/±10% C26404 (P); 4.7nF/50V/X7R/±10% C1538 (B); 6.8nF/50V/X7R/±10% C1542 (P); 10nF/50V/X7R/±10% C15195 (B); 22nF/50V/X7R/±10% C1532 (B); 100nF/16V/X7R/±10% C1525 (B); 100nF/50V/X7R/±10% C307331 (B); 220nF/16V/X7R/±10% C16772 (B); 470nF/10V/X5R/±10% C47339 (P); 1uF/25V/X5R/±10% C52923 (B); 2.2uF/6.3V/X5R/±20% C12530 (B); 4.7uF/10V/X5R/±20% C23733 (B); 10uF/6.3V/X5R/±20% C15525 (B)

### 7.3 0603 MLCC (48 entries): value / voltage / dielectric / tolerance, C-number (B or P)

3pF/50V/C0G/None C46219 (P); 4.7pF/50V/C0G/None C1669 (P); 6pF/50V/C0G/None C37474 (P); 6.8pF/50V/C0G/None C1679 (P); 8.2pF/50V/C0G/None C1685 (P); 10pF/50V/C0G/±5% C1634 (B); 12pF/50V/C0G/±5% C38523 (B); 15pF/50V/C0G/±5% C1644 (B); 18pF/50V/C0G/±5% C1647 (B); 20pF/50V/C0G/±5% C1648 (B); 22pF/50V/C0G/±5% C1653 (B); 27pF/50V/NP0/±5% C107045 (P); 30pF/50V/C0G/±5% C1658 (B); 33pF/50V/C0G/±5% C1663 (B); 47pF/50V/C0G/±5% C1671 (B); 56pF/50V/C0G/±5% C39148 (P); 68pF/50V/C0G/±5% C28262 (P); 100pF/50V/C0G/±5% C14858 (B); 150pF/50V/X7R/±10% C1594 (B); 200pF/50V/X7R/±10% C1600 (P); 220pF/50V/X7R/±10% C1603 (B); 330pF/50V/C0G/±5% C1664 (B); 470pF/50V/X7R/±10% C1620 (B); 680pF/50V/X7R/±10% C1630 (P); 1nF/50V/X7R/±10% C1588 (B); 1.5nF/50V/X7R/±10% C1595 (P); 2.2nF/50V/X7R/±10% C1604 (B); 2.7nF/50V/X7R/±10% C1609 (P); 3.3nF/50V/X7R/±10% C1613 (B); 4.7nF/50V/X7R/±10% C53987 (B); 6.8nF/50V/X7R/±10% C1631 (B); 8.2nF/50V/X7R/±10% C1322360 (B); 10nF/50V/X7R/±10% C57112 (B); 15nF/50V/X7R/±10% C1596 (P); 22nF/50V/X7R/±10% C21122 (B); 33nF/50V/X7R/±10% C21117 (B); 47nF/50V/X7R/±10% C1622 (B); 68nF/50V/X7R/±10% C31658 (P); 100nF/50V/X7R/±10% C14663 (B); 220nF/25V/X7R/±10% C21120 (B); 330nF/25V/X7R/±10% C1615 (P); 470nF/25V/X7R/±10% C1623 (B); 1uF/50V/X5R/±10% C15849 (B); 2.2uF/16V/X5R/±10% C23630 (B); 4.7uF/16V/X5R/±10% C19666 (B); 10uF/10V/X5R/±10% C19702 (B); 10uF/25V/X5R/±20% C96446 (B); 22uF/6.3V/X5R/±20% C59461 (B)

Observations from this snapshot (`[INF]`, from the lists above):
- Two Basic 100 nF 0402 X7R parts exist (C1525 at 16 V, C307331 at 50 V). Pick one.
- In this snapshot, 0402 bulk capacitance in the free tier tops out at 10 uF / 6.3 V X5R (C15525), with 4.7 uF / 10 V (C23733), 2.2 uF / 6.3 V (C12530) and 1 uF / 25 V (C52923). For higher voltage or less DC-bias loss, 0603 offers 10 uF / 10 V (C19702), 10 uF / 25 V (C96446), 22 uF / 6.3 V (C59461), 4.7 uF / 16 V (C19666).
- The 0603 snapshot (7.3) covers every common value in the free tier, so one package (`house.parts.passive_package`) is enough; the 0402 lists are for places where the room forces it.

## 8. Sources and what could not be verified

### 8.1 JLCPCB pages opened on 2026-12-05 (`[JLC]`)
- PCBA fee table: https://jlcpcb.com/help/article/pcb-assembly-price (Last updated Oct 22, 2026)
- PCBA capabilities (Economic vs Standard, Economic spec table, FAQ): https://jlcpcb.com/capabilities/pcb-assembly-capabilities
- PCB capabilities: https://jlcpcb.com/capabilities/Capabilities
- Extra-charge cases for PCB and stencils: https://jlcpcb.com/help/article/in-what-cases-will-there-be-charged-extra (Nov 10, 2026)
- Cost-reduction blog with real quotes: https://jlcpcb.com/blog/reduce-pcb-assembly-cost-prototype (Oct 13/14, 2026)
- Custom PCB cost blog: https://jlcpcb.com/blog/custom-pcb-cost (updated Dec 05, 2026)
- PCBA cost breakdown blog: https://jlcpcb.com/blog/pcba-cost-breakdown (updated Nov 18, 2026)
- PCBA FAQs: https://jlcpcb.com/help/article/pcb-assembly-faqs (Sep 09, 2026, partly stale numbers) and https://jlcpcb.com/help/article/pcb-assembly-faqs-part-2 (Sep 09, 2026)
- How to place a PCBA order: https://jlcpcb.com/help/article/how-do-i-place-a-pcba-order
- Review Before Payment: https://jlcpcb.com/help/article/review-before-payment-service-for-pcba-orders (Sep 23, 2026)
- Payment methods: https://jlcpcb.com/help/article/what-payment-methods-are-available
- Coupons: https://jlcpcb.com/help/article/new-customer-coupons; https://jlcpcb.com/news/free-assembly-1-6-layer-pcb-discount-8-20-layer-pcba (Feb 27, 2024, old: the "$8 setup" figure is outdated)
- Global sourcing: https://jlcpcb.com/help/article/how-to-use-jlcpcb-global-sourcing-parts-service
- Consigned parts (overseas): https://jlcpcb.com/help/article/how-to-consign-parts-to-jlcpcb (Dec 02, 2026)
- Shipping cost article: https://jlcpcb.com/help/article/how-much-does-shipping-cost
- Customs, duties and taxes: https://jlcpcb.com/help/article/customs,-duties-and-taxes
- BOM/CPL recommendations: https://jlcpcb.com/help/article/advice-for-bom-and-cpl-files-preparation
- Mark on PCB (order number removal): https://jlcpcb.com/help/article/how-to-mark-on-pcb (May 22, 2026)
- OSP news: https://jlcpcb.com/news/jlcpcb-pcb-osp-finish (Jul 31, 2026); OSP blog (snippet only, https://jlcpcb.com/blog/osp-pcb-surface-finish)
- FR4 price adjustment: https://jlcpcb.com/news/jlcpcb-fr4-pcb-price-adjustment-august2026
- $2 prototype page: https://jlcpcb.com/ads/pcb-prototype
- Prototype assembly page (search snippet): https://jlcpcb.com/solutions/pcb-prototype-assembly
- Part pages of the parts that were checked at the time (not kept: they belonged to one board).
- Q&A (Basic vs Preferred): https://jlcpcb.com/help/answers/detail/837-What-is-the-practical-difference-between-Basic-and-Preferred

### 8.2 Other pages
- Receita Federal, taxes (opened): https://www.gov.br/receitafederal/pt-br/assuntos/aduana-e-comercio-exterior/manuais/remessas-postal-e-expressa/preciso-pagar-impostos-nas-compras-internacionais/quais-sao-os-impostos-devidos
- Receita Federal, PRC-certified companies (opened and searched for JLCPCB/LCSC/EasyEDA, none found): https://www.gov.br/receitafederal/pt-br/assuntos/aduana-e-comercio-exterior/manuais/remessas-postal-e-expressa/empresas-certificadas-no-programa-remessa-conforme-prc
- `[3P]` tscircuit research doc, 2026-09-14 (opened): https://tscircuit.com/pixalynx/pixal-gps/blob/research/jlcpcb-stackup.md
- `[3P]` fabPlane GB dev cart pricing, 2026-10-01 (search snippet only): https://github.com/fabPlane/gb-devcart/blob/main/docs/jlcpcb-pricing.md
- `[3P]` Basic/Preferred mirror CSV (downloaded): https://cdfer.github.io/jlcpcb-parts-database/jlcpcb-components-basic-preferred.csv
- `[3P]` Japanese blog on free-tier resistors (opened): https://note.com/fota_effects/n/nd39854c588cd

### 8.3 Pages that failed to load or could not be read
- https://jlcpcb.com/help/article/pcb-assembly-service-fee returned 404.
- https://jlcpcb.com/help/article/Pricing-of-PCB-Assembly returned 404.
- https://jlcpcb.com/pcb-prototype returned 404.
- https://jlcpcb.com/help/article/how-to-use-jlcdfm returned 404. I could not read the JLCDFM help page; the DFM tool is only mentioned in the blog.
- https://cart.jlcpcb.com/quote (the live quote) is a JS app and could not be read, so no live quote was produced for any configuration.
- Part pages loaded, but live stock and price-break tables did not render in the fetched text.

### 8.4 Figures I could not verify (do not rely on them)
- A full PCB price table by layer count and size. Only the anchors in 2.1 exist, and the 4-layer $7 comes from a third party.
- Impedance-control fee, castellated-hole fee, gold-finger fee, and the exact ENIG premium. The ENIG premium of about +$16.60 to +$16.80 per small order is third-party.
- When "pre-reflow soldering $0.016/joint" and the "fixture" lines apply.
- Whether OSP is allowed on Economic PCBA (not in its finish table).
- Brazil: that JLCPCB is outside Remessa Conforme; how JLCPCB declares the value; the carrier's clearance fee.
- Shipping rates (no table; quote page only).
- Whether a WLCSP needs a particular finish: check the part's datasheet land pattern.
- Library type badges and stock taken from search results rather than the part page: read the part page.
- Whether a panel of identical designs counts as one design.

### 8.5 Conflicts between JLCPCB pages
- PCBA FAQ (Sep 09, 2026) lists older fees (setup $8.00, SMT $0.0017/joint, manual $0.0173/joint, $3 per extended part). The Oct 22, 2026 fee table is newer.
- FAQ part 2 item 9 says PCBA does not support Review Before Payment; the Sep 23, 2026 article says it does.
- Standard PCBA minimum BGA pitch: 0.3 mm (capabilities table) vs 0.35 mm (prototype-assembly page).
- Flex fixture fee: $23.57 (capabilities FAQ) vs $24.63 (fee table).
- "From $2.00" for 1-4 layers (ads page) vs "$7" for a 4-layer 5-pc order (third-party reading of the quote page).
- Via: capabilities page says 0.2/0.25 mm holes with via diameter < 0.45 mm cost more; the custom-pcb-cost blog says 0.2 mm hole with 0.45 mm pad is supported on 4+ layers without a micro-via premium. Consistent only if the pad is >= 0.45 mm.
