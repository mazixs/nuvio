(() => {
    const prism = document.querySelector('.prism');
    if (!prism) return;

    const layers = new Map(Array.from(prism.querySelectorAll('.layer'), layer => [layer.dataset.source, layer]));
    for (const link of prism.querySelectorAll('.info')) {
        const layer = layers.get(link.dataset.source);
        if (!layer) continue;
        const highlight = () => layer.classList.toggle('highlight', link.matches(':hover, :focus-visible'));
        for (const event of ['pointerenter', 'pointerleave', 'focus', 'blur']) {
            link.addEventListener(event, highlight);
        }
    }

    const caption = prism.querySelector('#caption');
    const original = caption.textContent;
    const bars = prism.querySelectorAll('#hist button');
    for (const bar of bars) {
        bar.addEventListener('click', () => {
            const select = bar.getAttribute('aria-pressed') !== 'true';
            for (const item of bars) {
                item.setAttribute('aria-pressed', String(select && item === bar));
            }
            caption.textContent = select ? bar.getAttribute('aria-label') : original;
        });
    }
})();
