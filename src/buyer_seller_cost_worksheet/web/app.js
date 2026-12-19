const form = document.querySelector("#estimate-form");
const preview = document.querySelector("#estimate-preview");
const status = document.querySelector("#estimate-status");
const printButton = document.querySelector("#print-button");
const clearButton = document.querySelector("#clear-button");
const scenarioButtons = [...document.querySelectorAll("[data-scenario]")];

const scenarios = {
  buyer: {
    label: "Financed buyer",
    title: "Purchaser's Estimated Costs",
    customerLabel: "Purchaser(s)",
    sections: [
      {
        title: "Customer & property",
        fields: [
          { name: "customer_name", label: "Purchaser(s)", type: "text", wide: true },
          { name: "property_address", label: "Subject property address", type: "text", wide: true },
          { name: "closing_date", label: "Estimated closing date", type: "date", required: true },
          { name: "status", label: "Offer status", type: "select", default: "Initial", options: [["Initial", "Initial"], ["Counter", "Counter"], ["Accepted", "Accepted"]] },
          { name: "county", label: "Tax schedule", type: "select", default: "all_others", options: [["all_others", "All other counties"], ["douglas_sarpy", "Douglas or Sarpy"]], help: "Select the county group used by the original worksheet." },
        ],
      },
      {
        title: "Purchase & financing",
        fields: [
          { name: "purchase_price", label: "Purchase price", type: "number", required: true, money: true, min: "0.01", step: "0.01" },
          { name: "down_payment_percent", label: "Down payment", type: "number", default: "5", suffix: "%", min: "0", max: "100", step: "0.01" },
          { name: "loan_type", label: "Financing type", type: "select", default: "conventional", options: [["conventional", "Conventional"], ["fha", "FHA"], ["va", "VA"]] },
          { name: "interest_rate_percent", label: "Interest rate", type: "number", suffix: "%", min: "0", max: "100", step: "0.01", help: "Enter the rate from the lender; leave blank if not yet known." },
          { name: "loan_term", label: "Loan term", type: "select", default: "30", options: [["30", "30 years"], ["20", "20 years"], ["15", "15 years"], ["10", "10 years"]] },
          { name: "escrow", label: "Escrow taxes and insurance?", type: "select", default: "yes", options: [["yes", "Yes"], ["no", "No"]] },
          { name: "annual_taxes", label: "Annual property taxes", type: "number", money: true, min: "0", step: "0.01" },
          { name: "annual_insurance", label: "Annual homeowner's & flood insurance", type: "number", money: true, min: "0", step: "0.01" },
          { name: "annual_association_dues", label: "Annual association dues", type: "number", money: true, min: "0", step: "0.01" },
        ],
      },
      {
        title: "Deposits & estimated credits",
        fields: [
          { name: "earnest_deposit", label: "Earnest money deposit", type: "number", money: true, min: "0", step: "0.01" },
          { name: "lender_paid_costs", label: "Estimated lender-paid costs", type: "number", money: true, min: "0", step: "0.01" },
          { name: "seller_paid_costs", label: "Proposed seller-paid costs", type: "number", money: true, min: "0", step: "0.01" },
        ],
      },
      {
        title: "Optional costs",
        fields: [
          { name: "home_warranty", label: "Buyer-paid home warranty", type: "number", money: true, min: "0", step: "0.01" },
          { name: "home_inspection", label: "Home inspection", type: "number", money: true, min: "0", step: "0.01" },
          { name: "radon_inspection", label: "Radon inspection", type: "number", money: true, min: "0", step: "0.01" },
          { name: "commission_percent", label: "Fee for professional services", type: "number", default: "7", suffix: "%", min: "0", max: "100", step: "0.01" },
        ],
      },
      { title: "Agent", fields: agentFields() },
    ],
  },
  cash: {
    label: "Cash buyer",
    title: "Purchaser's Estimated Costs — Cash",
    customerLabel: "Purchaser(s)",
    sections: [
      {
        title: "Customer & property",
        fields: [
          { name: "customer_name", label: "Purchaser(s)", type: "text", wide: true },
          { name: "property_address", label: "Subject property address", type: "text", wide: true },
          { name: "closing_date", label: "Estimated closing date", type: "date", required: true },
          { name: "status", label: "Offer status", type: "select", default: "Initial", options: [["Initial", "Initial"], ["Counter", "Counter"], ["Accepted", "Accepted"]] },
          { name: "purchase_price", label: "Purchase price", type: "number", required: true, money: true, min: "0.01", step: "0.01" },
          { name: "annual_taxes", label: "Annual property taxes", type: "number", money: true, min: "0", step: "0.01" },
        ],
      },
      {
        title: "Deposits & estimated credits",
        fields: [
          { name: "earnest_deposit", label: "Earnest money deposit", type: "number", money: true, min: "0", step: "0.01" },
          { name: "seller_paid_costs", label: "Proposed seller-paid costs", type: "number", money: true, min: "0", step: "0.01" },
          { name: "broker_admin_fee", label: "Broker administration fee", type: "number", default: "425", money: true, min: "0", step: "0.01" },
        ],
      },
      {
        title: "Optional costs",
        fields: [
          { name: "home_warranty", label: "Buyer-paid home warranty", type: "number", money: true, min: "0", step: "0.01" },
          { name: "home_inspection", label: "Home inspection", type: "number", money: true, min: "0", step: "0.01" },
          { name: "radon_inspection", label: "Radon inspection", type: "number", money: true, min: "0", step: "0.01" },
        ],
      },
      { title: "Agent", fields: agentFields() },
    ],
  },
  seller: {
    label: "Seller",
    title: "Seller's Estimated Proceeds",
    customerLabel: "Seller(s)",
    sections: [
      {
        title: "Customer & property",
        fields: [
          { name: "customer_name", label: "Seller(s)", type: "text", wide: true },
          { name: "property_address", label: "Subject property address", type: "text", wide: true },
          { name: "closing_date", label: "Estimated closing date", type: "date", required: true },
          { name: "status", label: "Offer status", type: "select", default: "Initial", options: [["Initial", "Initial"], ["Counter", "Counter"], ["Accepted", "Accepted"]] },
          { name: "county", label: "Tax schedule", type: "select", default: "all_others", options: [["all_others", "All other counties"], ["douglas_sarpy", "Douglas or Sarpy"]], help: "Select the county group used by the original worksheet." },
          { name: "selling_price", label: "Selling price", type: "number", required: true, money: true, min: "0.01", step: "0.01" },
          { name: "annual_taxes", label: "Annual property taxes", type: "number", money: true, min: "0", step: "0.01" },
          { name: "commission_percent", label: "Fee for professional services", type: "number", default: "4", suffix: "%", min: "0", max: "100", step: "0.01" },
        ],
      },
      {
        title: "Payoffs & sale costs",
        fields: [
          { name: "first_mortgage_payoff", label: "1st mortgage payoff balance", type: "number", money: true, min: "0", step: "0.01" },
          { name: "second_mortgage_payoff", label: "2nd mortgage payoff balance", type: "number", money: true, min: "0", step: "0.01" },
          { name: "third_mortgage_payoff", label: "3rd mortgage payoff balance", type: "number", money: true, min: "0", step: "0.01" },
          { name: "home_warranty", label: "Seller-paid home warranty", type: "number", money: true, min: "0", step: "0.01" },
          { name: "seller_paid_costs", label: "Seller-paid closing costs for buyer", type: "number", money: true, min: "0", step: "0.01" },
          { name: "miscellaneous", label: "Other miscellaneous costs", type: "number", money: true, min: "0", step: "0.01" },
        ],
      },
      { title: "Agent", fields: agentFields() },
    ],
  },
};

function agentFields() {
  return [
    { name: "agent_name", label: "Agent name", type: "text" },
    { name: "agent_phone", label: "Agent phone", type: "tel" },
  ];
}

let activeScenario = "buyer";
let savedValues = { buyer: {}, cash: {}, seller: {} };
let requestId = 0;
let pendingTimer;

function make(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}

function collectValues() {
  const values = Object.fromEntries(new FormData(form).entries());
  savedValues[activeScenario] = values;
  return { ...values, scenario: activeScenario };
}

function fieldControl(field, values) {
  const control = field.type === "select"
    ? document.createElement("select")
    : document.createElement("input");
  control.id = `field-${field.name}`;
  control.name = field.name;
  control.autocomplete = "off";

  if (field.type === "select") {
    for (const [value, label] of field.options) {
      const option = document.createElement("option");
      option.value = value;
      option.textContent = label;
      control.append(option);
    }
  } else {
    control.type = field.type;
    if (field.min !== undefined) control.min = field.min;
    if (field.max !== undefined) control.max = field.max;
    if (field.step !== undefined) control.step = field.step;
    if (field.required) control.required = true;
    if (field.type === "number") control.inputMode = "decimal";
  }

  const value = Object.hasOwn(values, field.name) ? values[field.name] : (field.default ?? "");
  control.value = value;
  if (field.money && field.type === "number") control.placeholder = "0.00";
  if (field.suffix) control.dataset.suffix = field.suffix;
  return control;
}

function renderForm() {
  const config = scenarios[activeScenario];
  const values = savedValues[activeScenario];
  form.replaceChildren();

  for (const section of config.sections) {
    const fieldset = make("fieldset", "form-section");
    fieldset.append(make("legend", "section-title", section.title));
    const grid = make("div", "field-grid");

    for (const field of section.fields) {
      const wrapper = make("div", `field${field.wide ? " field-wide" : ""}`);
      const label = make("label", "field-label", field.label);
      label.htmlFor = `field-${field.name}`;
      if (field.required) label.append(make("span", "required-mark", " *"));
      wrapper.append(label);

      const control = fieldControl(field, values);
      if (field.suffix) {
        const inputWrap = make("div", "input-with-suffix");
        inputWrap.append(control, make("span", "input-suffix", field.suffix));
        wrapper.append(inputWrap);
      } else {
        wrapper.append(control);
      }
      if (field.help) wrapper.append(make("small", "field-help", field.help));
      grid.append(wrapper);
    }

    fieldset.append(grid);
    form.append(fieldset);
  }
}

function updateScenarioButtons() {
  for (const button of scenarioButtons) {
    const selected = button.dataset.scenario === activeScenario;
    button.classList.toggle("is-active", selected);
    button.setAttribute("aria-pressed", String(selected));
  }
}

function requiredValuesPresent(values) {
  const priceKey = activeScenario === "seller" ? "selling_price" : "purchase_price";
  return Boolean(values.closing_date && values[priceKey]);
}

function addDefinitionList(parent, entries, className) {
  const list = make("dl", className);
  for (const entry of entries) {
    const item = make("div", "definition-item");
    item.append(make("dt", "", entry.label));
    item.append(make("dd", "", entry.value));
    list.append(item);
  }
  parent.append(list);
}

function renderGroup(group) {
  const section = make("section", "estimate-group");
  section.append(make("h3", "group-title", group.title));
  const list = make("dl", "estimate-rows");
  for (const row of group.rows) {
    const item = make("div", "estimate-row");
    item.append(make("dt", "", row.label));
    item.append(make("dd", "", currency.format(row.amount)));
    list.append(item);
  }
  section.append(list);
  if (group.total_label) {
    const total = make("div", "group-total");
    total.append(make("span", "", group.total_label));
    total.append(make("strong", "", currency.format(group.total_amount)));
    section.append(total);
  }
  return section;
}

const currency = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });

function renderEstimate(estimate) {
  const config = scenarios[estimate.scenario];
  preview.replaceChildren();
  preview.classList.add("has-estimate");

  const documentHeader = make("div", "sheet-header");
  const brand = make("div", "sheet-brand");
  brand.append(make("span", "sheet-brand-mark", "C"), make("span", "", "PROPERTY COST ESTIMATE"));
  documentHeader.append(brand);
  documentHeader.append(make("p", "sheet-status", `${estimate.header.status} offer`));
  preview.append(documentHeader);

  const title = make("div", "sheet-title");
  title.append(make("p", "eyebrow", "Prepared for"));
  title.append(make("h2", "", estimate.header.customer_name));
  title.append(make("p", "sheet-subtitle", config.title));
  preview.append(title);

  const meta = [
    { label: "Property", value: estimate.header.property_address },
    ...(estimate.header.tax_schedule ? [{ label: "Tax schedule", value: estimate.header.tax_schedule }] : []),
    { label: "Estimated closing", value: estimate.header.closing_date },
    { label: "Prepared", value: estimate.header.prepared_on },
  ];
  if (estimate.header.agent_name) meta.push({ label: "Agent", value: estimate.header.agent_name });
  if (estimate.header.agent_phone) meta.push({ label: "Agent phone", value: estimate.header.agent_phone });
  addDefinitionList(preview, meta, "sheet-meta");

  const summary = make("div", "summary-strip");
  for (const item of estimate.summary) {
    const tile = make("div", "summary-tile");
    tile.append(make("span", "summary-label", item.label));
    tile.append(make("strong", "summary-value", currency.format(item.amount)));
    summary.append(tile);
  }
  preview.append(summary);

  const primary = make("div", "primary-total");
  primary.append(make("span", "primary-label", estimate.primary.label));
  primary.append(make("strong", "primary-value", currency.format(estimate.primary.amount)));
  if (estimate.secondary) {
    const secondary = make("div", "secondary-total");
    secondary.append(make("span", "", estimate.secondary.label));
    secondary.append(make("strong", "", currency.format(estimate.secondary.amount)));
    primary.append(secondary);
  }
  preview.append(primary);

  const groups = make("div", `estimate-groups scenario-${estimate.scenario}`);
  for (const group of estimate.groups) groups.append(renderGroup(group));
  preview.append(groups);

  const sheetFooter = make("footer", "sheet-footer");
  sheetFooter.append(make("p", "", "The above information is believed to be reliable but is not guaranteed. Final figures are determined at closing."));
  sheetFooter.append(make("p", "source-note", estimate.assumption));
  preview.append(sheetFooter);
}

function showEmpty(message) {
  preview.replaceChildren();
  preview.classList.remove("has-estimate");
  const empty = make("div", "empty-preview");
  empty.append(make("span", "empty-mark", "C"));
  empty.append(make("h3", "", "Your estimate will appear here"));
  empty.append(make("p", "", message));
  preview.append(empty);
  printButton.disabled = true;
}

async function calculate() {
  const values = collectValues();
  const currentRequest = ++requestId;
  if (!requiredValuesPresent(values)) {
    status.textContent = "Enter the price and estimated closing date to start your estimate.";
    showEmpty("Add a price and closing date. The estimate will recalculate as you complete the form.");
    return;
  }

  status.textContent = "Updating estimate…";
  try {
    const response = await fetch("/api/estimate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(values),
    });
    const result = await response.json();
    if (currentRequest !== requestId) return;
    if (!response.ok) throw new Error(result.error || "Could not calculate this estimate.");
    renderEstimate(result);
    status.textContent = "Estimate ready to review. Confirm the assumptions before printing.";
    printButton.disabled = false;
  } catch (error) {
    if (currentRequest !== requestId) return;
    status.textContent = error.message;
    showEmpty(error.message);
  }
}

function scheduleCalculation() {
  clearTimeout(pendingTimer);
  printButton.disabled = true;
  status.textContent = "Updating estimate…";
  pendingTimer = setTimeout(calculate, 180);
}

form.addEventListener("input", scheduleCalculation);
form.addEventListener("change", scheduleCalculation);

for (const button of scenarioButtons) {
  button.addEventListener("click", () => {
    if (button.dataset.scenario === activeScenario) return;
    clearTimeout(pendingTimer);
    requestId += 1;
    collectValues();
    activeScenario = button.dataset.scenario;
    updateScenarioButtons();
    renderForm();
    status.textContent = "Enter the price and estimated closing date to start your estimate.";
    showEmpty("Add a price and closing date. The estimate will recalculate as you complete the form.");
  });
}

clearButton.addEventListener("click", () => {
  clearTimeout(pendingTimer);
  requestId += 1;
  savedValues[activeScenario] = {};
  renderForm();
  status.textContent = "Estimate cleared. Enter the price and estimated closing date to begin again.";
  showEmpty("Your entries have been cleared from this estimate.");
});

printButton.addEventListener("click", () => window.print());

renderForm();
showEmpty("Add a price and closing date. The estimate will recalculate as you complete the form.");
