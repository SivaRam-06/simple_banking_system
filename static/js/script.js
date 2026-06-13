document.addEventListener('DOMContentLoaded', () => {
    const countUpElements = document.querySelectorAll('[data-count]');
    countUpElements.forEach((element) => {
        const target = parseFloat(element.dataset.count);
        let current = 0;
        const increment = target / 60;
        const interval = setInterval(() => {
            current += increment;
            if (current >= target) {
                element.textContent = target.toFixed(2);
                clearInterval(interval);
            } else {
                element.textContent = current.toFixed(2);
            }
        }, 16);
    });
});
