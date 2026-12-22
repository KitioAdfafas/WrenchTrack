let sentForms = new WeakSet();

function submitOnce(event) {
    // A form's own handlers run first, so a cancelled confirm ends up here
    if (event.defaultPrevented || event.target.method !== "post") {
        return;
    }
    if (sentForms.has(event.target)) {
        event.preventDefault();
        return;
    }
    sentForms.add(event.target);
}

function forgetSentForms(event) {
    // Only for a page restored by the Back button, not the end of a normal load
    if (event.persisted) {
        sentForms = new WeakSet();
    }
}

document.addEventListener("submit", submitOnce);
window.addEventListener("pageshow", forgetSentForms);
