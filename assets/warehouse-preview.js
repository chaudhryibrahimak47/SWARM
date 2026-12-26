(() => {
    const data = JSON.parse(document.getElementById("demo-data").textContent);
    const control = id => document.getElementById("demo-" + id);
    const board = document.querySelector(".swarm-demo__board");
    const robots = [...board.querySelectorAll("[data-robot]")];
    const routes = [...board.querySelectorAll("[data-route]")];
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    const storageKey = "swarm-overview-playback";
    let saved = null;
    try { saved = JSON.parse(sessionStorage.getItem(storageKey)); } catch { /* storage is optional */ }
    let tick = Math.min(data.makespan, Math.max(0, Number(saved?.tick) || 0));
    let playing = !data.reduced && !reduced.matches && !saved;
    let previous = 0;
    let shownTick = -1;
    let request = 0;

    function remember() {
        try {
            sessionStorage.setItem(storageKey, JSON.stringify({
                tick: Math.floor(tick),
                robot: control("robot").value,
                paths: control("paths").checked,
                speed: control("speed").value,
            }));
        } catch { /* storage is optional */ }
    }

    function paint(force = false) {
        const exact = Math.min(data.makespan, Math.floor(tick + 1e-6));
        const fraction = data.reduced || reduced.matches ? 0 : tick % 1;
        for (const node of robots) {
            const path = data.paths[node.dataset.robot];
            const a = path[Math.min(exact, path.length - 1)];
            const b = path[Math.min(exact + 1, path.length - 1)];
            const x = (a[0] + (b[0] - a[0]) * fraction + .5) * data.cell;
            const y = (a[1] + (b[1] - a[1]) * fraction + .5) * data.cell;
            node.style.transform = `translate(${x}px, ${y}px)`;
        }
        if (shownTick === exact && !force) return;
        shownTick = exact;
        control("timeline").value = exact;
        control("tick").textContent = `${exact} / ${data.makespan} ticks`;
        remember();
        const selected = control("robot").value;
        if (!selected) {
            control("detail").textContent = "Select a robot to inspect its route.";
            return;
        }
        const path = data.paths[selected];
        const arrival = path.length - 1;
        const progress = Math.min(exact, arrival);
        const waiting = path.slice(1, progress + 1).filter(([x, y], i) => path[i][0] === x && path[i][1] === y).length;
        const goal = path.at(-1);
        const state = progress === arrival ? "At goal" : progress === 0 ? "Ready" :
            path[progress].every((value, i) => value === path[progress - 1][i]) ? "Waiting" : "Moving";
        control("detail").textContent = `${state} · Goal (${goal.join(", ")}) · ${progress}/${arrival} route ticks · ${waiting} wait ticks`;
    }

    function run(now) {
        if (!playing) return;
        if (previous) tick = Math.min(data.makespan, tick + Math.min(now - previous, 100) * 0.003 * Number(control("speed").value));
        previous = now;
        paint();
        if (tick < data.makespan) request = requestAnimationFrame(run);
        else stop();
    }

    function stop() {
        playing = false;
        previous = 0;
        tick = Math.floor(tick + 1e-6);
        cancelAnimationFrame(request);
        control("play").textContent = tick >= data.makespan ? "Replay" : "Play";
        paint(true);
    }

    function play() {
        if (tick >= data.makespan) tick = 0;
        previous = 0;
        playing = true;
        control("play").textContent = "Pause";
        request = requestAnimationFrame(run);
    }

    function focus(value) {
        control("robot").value = value;
        for (const node of robots) {
            const active = node.dataset.robot === value;
            node.classList.toggle("dimmed", Boolean(value) && !active);
            node.classList.toggle("selected", active);
            node.setAttribute("aria-pressed", String(active));
        }
        for (const route of routes) route.classList.toggle("dimmed", Boolean(value) && route.dataset.route !== value);
        paint(true);
    }

    control("play").addEventListener("click", () => playing ? stop() : play());
    control("timeline").addEventListener("input", event => {
        stop();
        tick = Number(event.target.value);
        paint(true);
    });
    control("robot").addEventListener("change", event => focus(event.target.value));
    control("paths").addEventListener("change", event => {
        board.classList.toggle("hide-paths", !event.target.checked);
        remember();
    });
    control("speed").addEventListener("change", remember);
    reduced.addEventListener("change", event => { if (event.matches) { stop(); paint(true); } });
    for (const node of robots) {
        node.addEventListener("click", () => focus(node.dataset.robot));
        node.addEventListener("keydown", event => {
            if (["Enter", " "].includes(event.key)) {
                event.preventDefault();
                focus(node.dataset.robot);
            }
        });
    }
    if (saved) {
        if (["0.5", "1", "2"].includes(saved.speed)) control("speed").value = saved.speed;
        control("paths").checked = saved.paths !== false;
        board.classList.toggle("hide-paths", !control("paths").checked);
        focus(Object.hasOwn(data.paths, saved.robot) ? saved.robot : "");
    } else {
        paint();
    }
    if (playing) play();
})();
