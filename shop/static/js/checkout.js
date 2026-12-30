const form = document.getElementById('payment-form');
const submitButton = document.getElementById('submit');
const messageBox = document.getElementById('payment-message');

const { publishableKey, bookId, orderId, amount, currency, paymentMethodConfiguration } =
  form.dataset;
const submitLabel = submitButton.textContent;
let email = '';

function showMessage(text) {
  messageBox.textContent = text;
  messageBox.hidden = !text;
}

function setSubmitting(isSubmitting) {
  submitButton.disabled = isSubmitting;
  submitButton.textContent = isSubmitting ? 'Processing…' : submitLabel;
}

async function createPaymentIntent(customer) {
  const response = await fetch('/api/payment-intents', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ bookId, orderId, customer }),
  });
  if (!response.ok) {
    const { error } = await response.json();
    if (error.type) throw error;
    throw new Error(`Could not create the PaymentIntent (HTTP ${response.status})`);
  }
  const { clientSecret } = await response.json();
  return clientSecret;
}

async function pay(stripe, elements) {
  try {
    const { error: submitError } = await elements.submit();
    if (submitError) return submitError;

    const { value } = await elements.getElement('address').getValue();
    const { name, phone, address } = value;

    // Created only now, so just visiting the page leaves nothing behind in Stripe
    const clientSecret = await createPaymentIntent({ email, name, phone, address });

    const { error } = await stripe.confirmPayment({
      elements,
      clientSecret,
      confirmParams: {
        return_url: new URL('/success', window.location.href).href,
        receipt_email: email,
      },
    });
    if (error?.code === 'payment_intent_unexpected_state' && error.payment_intent) {
      // An earlier attempt already went through, so show its result
      const query = new URLSearchParams({
        payment_intent: error.payment_intent.id,
        payment_intent_client_secret: clientSecret,
      });
      window.location.assign(`/success?${query}`);
      return undefined;
    }
    return error;
  } catch (err) {
    console.error(err);
    return err;
  }
}

function messageFor(error) {
  // Stripe already shows these next to the field
  if (error.type === 'validation_error') return '';

  // No type means our app or the network failed, so show a general message
  return error.type
    ? error.message
    : 'Something went wrong on our side. Please try again.';
}

function setUpCheckout() {
  if (!window.Stripe) {
    showMessage(
      'The payment form could not be loaded. Check your connection, pause any ad blocker and refresh the page.',
    );
    return;
  }

  const stripe = window.Stripe(publishableKey);

  // Stripe uses these to choose payment methods; the server decides what is charged
  const elements = stripe.elements({
    mode: 'payment',
    amount: Number(amount),
    currency,
    // Has to match the PaymentIntent; blank means the account's default
    ...(paymentMethodConfiguration && { paymentMethodConfiguration }),
  });

  const contactDetailsElement = elements.create('contactDetails');
  contactDetailsElement.mount('#contact-details-element');
  contactDetailsElement.on('change', ({ value }) => {
    email = value.email;
  });

  // Stripe saves this on the payment as the shipping details
  const addressElement = elements.create('address', {
    mode: 'shipping',
    fields: { phone: 'always' },
    validation: { phone: { required: 'always' } },
  });
  addressElement.mount('#address-element');

  const paymentElement = elements.create('payment');
  paymentElement.mount('#payment-element');

  const loading = new Set([contactDetailsElement, addressElement, paymentElement]);
  for (const element of loading) {
    element.on('ready', () => {
      loading.delete(element);
      submitButton.disabled = loading.size > 0;
    });
    element.on('loaderror', ({ error }) => showMessage(error.message));
  }

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    showMessage('');
    setSubmitting(true);

    const error = await pay(stripe, elements);
    if (!error) return;

    showMessage(messageFor(error));
    setSubmitting(false);
  });
}

// Going back after paying can restore this page with its old order, so start a new one
window.addEventListener('pageshow', (event) => {
  if (event.persisted) window.location.reload();
});

// Otherwise going back after paying would say again that the payment failed
const url = new URL(window.location.href);
url.searchParams.delete('payment');
window.history.replaceState(null, '', url);

setUpCheckout();
