() => {
  document.title = 'Tilyekbyerdi Khabai · Digital Twin';

  const focusInput = () => {
    const area = document.querySelector('.twin-input textarea');
    if (area) area.focus();
  };
  setTimeout(focusInput, 300);

  // Put the cursor back in the message box whenever Gradio re-enables it
  // (that is, after the twin finishes answering).
  const watchTextarea = (area) => {
    if (area.dataset.twinWatched) return;
    area.dataset.twinWatched = '1';
    let wasDisabled = area.disabled || area.readOnly;
    new MutationObserver(() => {
      const isDisabled = area.disabled || area.readOnly;
      if (wasDisabled && !isDisabled) area.focus();
      wasDisabled = isDisabled;
    }).observe(area, { attributes: true, attributeFilter: ['disabled', 'readonly'] });
  };

  const scan = () => document.querySelectorAll('.twin-input textarea').forEach(watchTextarea);
  setTimeout(scan, 500);
  new MutationObserver(scan).observe(document.body, { childList: true, subtree: true });
}
