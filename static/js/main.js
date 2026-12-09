document.querySelectorAll(".share-btn").forEach(button => {
  button.addEventListener("click", async () => {
    const text = button.dataset.share || "MCSW community";
    try {
      if (navigator.share) await navigator.share({title: "MCSW", text});
      else if (navigator.clipboard) { await navigator.clipboard.writeText(text); button.textContent = "✓ Copied"; }
      else button.textContent = "Copy unavailable";
    } catch (_) {}
  });
});
