// ===== CARDIO — frontend logic =====

const form       = document.getElementById('predictForm');
const submitBtn  = document.getElementById('submitBtn');
const result     = document.getElementById('result');
const closeBtn   = document.getElementById('closeBtn');
const loading    = document.getElementById('loading');

const probValue    = document.getElementById('probValue');
const riskBand     = document.getElementById('riskBand');
const verdictTitle = document.getElementById('verdictTitle');
const verdictText  = document.getElementById('verdictText');
const meterFill    = document.getElementById('meterFill');

const METER_LENGTH = 251; // arc length in SVG units

// ---------- form submit ----------
form.addEventListener('submit', async (e) => {
  e.preventDefault();

  // Gather form data
  const formData = new FormData(form);
  const payload = Object.fromEntries(formData.entries());

  // Show loading state
  loading.classList.add('show');
  loading.setAttribute('aria-hidden', 'false');
  submitBtn.disabled = true;

  try {
    // Small artificial delay so the loading animation is visible (feels intentional)
    await new Promise(r => setTimeout(r, 700));

    const response = await fetch('/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    const data = await response.json();

    if (!data.success) {
      throw new Error(data.error || 'Prediction failed');
    }

    showResult(data);

  } catch (err) {
    alert('Something went wrong: ' + err.message);
    console.error(err);
  } finally {
    loading.classList.remove('show');
    loading.setAttribute('aria-hidden', 'true');
    submitBtn.disabled = false;
  }
});

// ---------- show result ----------
function showResult(data) {
  const prob = data.probability; // 0–100
  const risk = data.risk_level;  // Low / Moderate / High

  // Set verdict text
  riskBand.textContent = `${risk} Risk`;
  riskBand.setAttribute('data-risk', risk);

  if (data.prediction === 1) {
    verdictTitle.textContent = 'Elevated cardiovascular risk detected.';
    verdictText.textContent = 'The model identifies patterns associated with heart disease in this profile. A clinical evaluation is strongly recommended.';
  } else if (risk === 'Moderate') {
    verdictTitle.textContent = 'Borderline indicators present.';
    verdictText.textContent = 'Some risk factors are present. Consider lifestyle review and a routine check-up with your physician.';
  } else {
    verdictTitle.textContent = 'No strong disease signal.';
    verdictText.textContent = 'Based on the inputs provided, the model does not detect strong indicators of heart disease. Maintain healthy habits.';
  }

  // Reset meter
  meterFill.style.strokeDashoffset = METER_LENGTH;
  probValue.textContent = '0';

  // Show modal
  result.classList.add('show');
  result.setAttribute('aria-hidden', 'false');

  // Animate meter fill — based on probability
  requestAnimationFrame(() => {
    setTimeout(() => {
      const offset = METER_LENGTH - (METER_LENGTH * (prob / 100));
      meterFill.style.strokeDashoffset = offset;
      animateNumber(probValue, 0, prob, 1400);
    }, 200);
  });
}

// ---------- animated number counter ----------
function animateNumber(el, from, to, duration) {
  const start = performance.now();
  function tick(now) {
    const t = Math.min(1, (now - start) / duration);
    // ease-out cubic
    const eased = 1 - Math.pow(1 - t, 3);
    const value = from + (to - from) * eased;
    el.textContent = value.toFixed(1);
    if (t < 1) requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
}

// ---------- close result ----------
closeBtn.addEventListener('click', closeResult);
result.addEventListener('click', (e) => {
  if (e.target === result) closeResult();
});
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && result.classList.contains('show')) closeResult();
});

function closeResult() {
  result.classList.remove('show');
  result.setAttribute('aria-hidden', 'true');
}
