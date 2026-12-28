/* Curated demo samples for instant DarkGuard AI testing */
window.DARKGUARD_SAMPLES = {
  checkout: {
    sourceType: "text",
    title: "Flash Sale Checkout Screen",
    content: `HURRY! Your exclusive 40% discount expires in 04:59 — act now before it's gone!
Only 2 items left in stock at this price! 38 people are viewing this item right now!
Someone in Mumbai just bought this 2 minutes ago!

We've automatically added the $14.99 Extended Protection Plan to your cart for your convenience.
Additional mandatory service fee and handling charge will apply at the final checkout step.

[Button] Claim My Discount Now
[Link] No thanks, I hate saving money and prefer paying full price.`
  },

  subscription: {
    sourceType: "text",
    title: "Annual SaaS Free Trial Modal",
    content: `Start your 7-day free trial! Credit card required for your free trial.
Your free trial automatically renews at $49.99/month unless canceled 48 hours prior. Non-refundable annual billing applies after trial.

To cancel your membership, please call our retention desk Monday–Friday 9am–5pm. Cancellation requests cannot be canceled online and require 30 days prior written notice to cancel.

[ ] Uncheck this box if you do not wish to stop receiving partner emails.
By continuing, you agree to receive promotional SMS and partner offers. We share your personal data with over 150 trusted third-party partners.`
  },

  cookieHtml: {
    sourceType: "html",
    title: "Asymmetric Cookie Banner & Add-on HTML",
    content: `<!DOCTYPE html>
<html>
<head><title>Promo Checkout</title></head>
<body>
  <div class="countdown-timer" id="flash-timer">Offer ends in 09:42 remaining!</div>
  <form>
    <label for="opt-insurance">
      <input type="checkbox" id="opt-insurance" name="insurance" checked>
      Add $19.99 Shipping Protection &amp; Newsletter Updates
    </label>
    <p style="font-size: 8px; opacity: 0.35;">
      Auto-renewal charge of $29.99/mo begins automatically after 7 days unless canceled.
    </p>
  </form>
  <div class="cookie-banner">
    <p>Skip privacy settings and accept all cookies for the best experience.</p>
    <button class="btn-big">Accept All</button>
    <a href="#prefs" style="font-size: 9px; opacity: 0.4;">manage preferences</a>
  </div>
</body>
</html>`
  },

  clean: {
    sourceType: "text",
    title: "Transparent Ethical Pricing Page",
    content: `Pro Plan — $19/month total (no hidden fees; applicable local taxes shown before payment).
Includes a 14-day free trial with no credit card required. If you choose to subscribe later, you can cancel anytime in two clicks from Account Settings.

Optional add-ons and email updates are unchecked by default.
Cookie preferences: [Accept All] [Reject Non-Essential] [Customize]

Available at this standard price every day.`
  }
};
