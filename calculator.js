const BREEDS = {
  dog: [
    { name: "Mixed / Unknown", factor: 1.0 },
    { name: "Labrador Retriever", factor: 1.1 },
    { name: "Golden Retriever", factor: 1.2 },
    { name: "German Shepherd", factor: 1.3 },
    { name: "Bulldog", factor: 1.5 },
    { name: "French Bulldog", factor: 1.6 },
    { name: "Poodle", factor: 0.9 },
    { name: "Beagle", factor: 1.1 },
    { name: "Rottweiler", factor: 1.4 },
    { name: "Boxer", factor: 1.3 },
    { name: "Siberian Husky", factor: 1.2 },
    { name: "Great Dane", factor: 1.5 },
    { name: "Chihuahua", factor: 1.0 },
    { name: "Shih Tzu", factor: 1.1 },
    { name: "Yorkshire Terrier", factor: 1.0 },
    { name: "Dachshund", factor: 1.1 },
    { name: "Corgi", factor: 1.2 },
    { name: "Border Collie", factor: 1.0 },
    { name: "Doberman", factor: 1.4 },
    { name: "Maltese", factor: 0.9 },
  ],
  cat: [
    { name: "Mixed / Unknown", factor: 1.0 },
    { name: "Persian", factor: 1.4 },
    { name: "Maine Coon", factor: 1.3 },
    { name: "Siamese", factor: 1.1 },
    { name: "Ragdoll", factor: 1.2 },
    { name: "Bengal", factor: 1.2 },
    { name: "British Shorthair", factor: 1.2 },
    { name: "Abyssinian", factor: 1.0 },
    { name: "Scottish Fold", factor: 1.3 },
    { name: "Sphynx", factor: 1.4 },
    { name: "Norwegian Forest Cat", factor: 1.1 },
    { name: "Burmese", factor: 1.0 },
    { name: "Russian Blue", factor: 0.9 },
  ],
  other: [
    { name: "Rabbit", factor: 1.0 },
    { name: "Guinea Pig", factor: 0.9 },
    { name: "Hamster", factor: 0.8 },
    { name: "Bird / Parrot", factor: 1.1 },
    { name: "Ferret", factor: 1.2 },
    { name: "Turtle / Tortoise", factor: 0.9 },
    { name: "Other Small Animal", factor: 0.85 },
  ],
};

const BASE_RATES = { dog: 45, cat: 28, other: 18 };

function getAgeFactor(age) {
  if (age <= 1) return 0.75;
  if (age <= 3) return 0.90;
  if (age <= 6) return 1.00;
  if (age <= 9) return 1.35;
  if (age <= 12) return 1.65;
  return 2.00;
}

function getAgeLabel(age) {
  if (age <= 1) return "Puppy / Kitten (discounted)";
  if (age <= 3) return "Young adult";
  if (age <= 6) return "Adult";
  if (age <= 9) return "Mature";
  if (age <= 12) return "Senior";
  return "Geriatric";
}

function calculatePremium(petType, breedName, age) {
  const base = BASE_RATES[petType];
  const breedData = (BREEDS[petType] || []).find((b) => b.name === breedName);
  const breedFactor = breedData ? breedData.factor : 1.0;
  const ageFactor = getAgeFactor(Number(age));

  const monthly = Math.round(base * ageFactor * breedFactor * 100) / 100;
  const annual = Math.round(monthly * 11 * 100) / 100; // one month free on annual

  return {
    monthly,
    annual,
    base,
    ageFactor,
    breedFactor,
    ageLabel: getAgeLabel(Number(age)),
  };
}

// ── DOM logic ──────────────────────────────────────────────────────────────────

const petTypeInputs = document.querySelectorAll('input[name="petType"]');
const breedSelect = document.getElementById("breed");
const ageInput = document.getElementById("age");
const form = document.getElementById("calculator-form");
const resultsEl = document.getElementById("results");
const monthlyEl = document.getElementById("monthly-amount");
const annualEl = document.getElementById("annual-amount");
const breakdownEl = document.getElementById("breakdown-details");

function populateBreeds(petType) {
  breedSelect.innerHTML = "";
  const placeholder = document.createElement("option");
  placeholder.value = "";
  placeholder.textContent = "-- Select a breed --";
  placeholder.disabled = true;
  placeholder.selected = true;
  breedSelect.appendChild(placeholder);

  (BREEDS[petType] || []).forEach((b) => {
    const opt = document.createElement("option");
    opt.value = b.name;
    opt.textContent = b.name;
    breedSelect.appendChild(opt);
  });
}

petTypeInputs.forEach((input) => {
  input.addEventListener("change", () => {
    populateBreeds(input.value);
    resultsEl.classList.add("hidden");
  });
});

form.addEventListener("submit", (e) => {
  e.preventDefault();

  const petType = document.querySelector('input[name="petType"]:checked')?.value;
  const breed = breedSelect.value;
  const age = ageInput.value;

  if (!petType || !breed || age === "") return;
  if (Number(age) < 0 || Number(age) > 25) {
    ageInput.setCustomValidity("Age must be between 0 and 25.");
    ageInput.reportValidity();
    return;
  }
  ageInput.setCustomValidity("");

  const result = calculatePremium(petType, breed, age);

  monthlyEl.textContent = `$${result.monthly.toFixed(2)}`;
  annualEl.textContent = `$${result.annual.toFixed(2)}`;

  breakdownEl.innerHTML = `
    <div class="breakdown-row">
      <span>Base rate (${petType})</span>
      <span>$${result.base.toFixed(2)}/mo</span>
    </div>
    <div class="breakdown-row">
      <span>Age factor &mdash; ${result.ageLabel}</span>
      <span>&times; ${result.ageFactor.toFixed(2)}</span>
    </div>
    <div class="breakdown-row">
      <span>Breed factor &mdash; ${breed}</span>
      <span>&times; ${result.breedFactor.toFixed(2)}</span>
    </div>
  `;

  resultsEl.classList.remove("hidden");
  resultsEl.scrollIntoView({ behavior: "smooth", block: "nearest" });
});
