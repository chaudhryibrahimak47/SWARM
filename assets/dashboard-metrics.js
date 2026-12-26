(() => {
    const seen = window.swarmMetricValues ??= new Map();
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
    const metricSelector = ".st-key-dashboard_kpis [data-testid='stMetricValue']";

    function refresh() {
        if (reduced.matches || document.querySelector(".swarm-reduced-flag")) return;
        for (const metric of document.querySelectorAll(metricSelector)) {
            const card = metric.closest("[class*='st-key-kpi_card_']");
            const id = [...card.classList].find(name => name.startsWith("st-key-kpi_card_"));
            const label = metric.textContent.trim();
            if (seen.get(id) === label) continue;
            const previous = seen.get(id);
            seen.set(id, label);
            if (!/^[\d,.]+%?$/.test(label)) continue;
            const value = Number(label.replaceAll(",", "").replace("%", ""));
            const start = previous ? Number(previous.replaceAll(",", "").replace("%", "")) : 0;
            const percentage = label.endsWith("%");
            const format = new Intl.NumberFormat("en", {minimumFractionDigits: percentage ? 1 : 0,
                                                        maximumFractionDigits: percentage ? 1 : 0});
            const began = performance.now();
            function frame(now) {
                if (!metric.isConnected || seen.get(id) !== label || reduced.matches ||
                    document.querySelector(".swarm-reduced-flag") || now - began >= 430) {
                    metric.removeAttribute("data-counting");
                    return;
                }
                const progress = 1 - (1 - (now - began) / 430) ** 3;
                metric.dataset.counting = format.format((Number.isFinite(start) ? start : 0) +
                    (value - (Number.isFinite(start) ? start : 0)) * progress) + (percentage ? "%" : "");
                requestAnimationFrame(frame);
            }
            requestAnimationFrame(frame);
        }
    }

    window.swarmMetricObserver?.disconnect();
    let scheduled = false;
    window.swarmMetricObserver = new MutationObserver(() => {
        if (scheduled) return;
        scheduled = true;
        requestAnimationFrame(() => {
            scheduled = false;
            refresh();
        });
    });
    window.swarmMetricObserver.observe(document.body, {childList: true, subtree: true, characterData: true});
    refresh();
})();
