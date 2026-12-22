"use strict";
(() => {
    const csrf = document.getElementById("remote-csrf").value;
    const frame = document.getElementById("remote-frame");
    const status = document.getElementById("remote-status");
    const origin = document.getElementById("remote-origin");
    const field = document.getElementById("remote-text");
    const send = document.getElementById("remote-send");
    let busy = false, closed = false;
    async function command(action, value = "") {
        if (closed) return false;
        if (busy) {
            if (action !== "remote_frame") status.textContent = "Browser is busy. Please wait a moment.";
            return false;
        }
        busy = true;
        try {
            const response = await fetch("/remote-action", {
                method: "POST", credentials: "same-origin", cache: "no-store",
                body: new URLSearchParams({csrf, action, value})
            });
            if (!response.ok || !response.headers.get("content-type").includes("application/json"))
                throw new Error("Connection expired or browser unavailable. Return to accounts and reopen.");
            const result = await response.json();
            if (result.image) {
                frame.src = "data:image/png;base64," + result.image;
                origin.textContent = result.origin || "No HTTPS provider loaded";
                field.type = result.focus === "password" ? "password" : "text";
                field.disabled = send.disabled = !result.origin.startsWith("https://") ||
                    !["text", "search", "password"].includes(result.focus);
                status.textContent = field.disabled ? "Click the page to interact." : "Text field selected.";
            }
            return true;
        } catch (error) {
            status.textContent = error.message;
            closed = true;
            field.disabled = send.disabled = true;
            return false;
        } finally {
            busy = false;
        }
    }
    frame.addEventListener("click", event => {
        const rect = frame.getBoundingClientRect();
        const x = (event.clientX - rect.left) / rect.width;
        const y = (event.clientY - rect.top) / rect.height;
        if (frame.complete && frame.naturalWidth) command("remote_click", x + "," + y);
    });
    frame.addEventListener("wheel", event => {
        event.preventDefault();
        command("remote_scroll", String(Math.max(-1000, Math.min(1000, Math.round(event.deltaY)))));
    }, {passive: false});
    document.querySelectorAll("[data-action]").forEach(button => {
        button.addEventListener("click", () => command(button.dataset.action, button.dataset.value || ""));
    });
    document.getElementById("remote-text-form").addEventListener("submit", event => {
        event.preventDefault();
        if (closed || field.disabled) return;
        if (busy) { status.textContent = "Browser is busy. Please wait a moment."; return; }
        const text = field.value;
        field.value = "";
        command("remote_text", text);
    });
    async function finish(event) {
        event.preventDefault();
        if (busy) { status.textContent = "Wait for the current browser operation."; return; }
        if (!closed) await command("remote_end");
        closed = true;
        window.location.assign("/settings/accounts");
    }
    document.getElementById("remote-done").addEventListener("click", finish);
    document.getElementById("remote-exit").addEventListener("click", finish);
    async function poll() {
        if (closed) return;
        if (!document.hidden) await command("remote_frame");
        if (!closed) window.setTimeout(poll, 1800);
    }
    poll();
})();
