(() => {
  const period = document.querySelector('#id_period'), title = document.querySelector('#id_title');
  const term = document.querySelector('#term-eval'), absent = document.querySelector('#id_absent'), score = document.querySelector('#id_score');
  function sync() {
    const isTerm = ['ترم اول', 'ترم دوم'].includes(period.value);
    term.hidden = term.disabled = !isTerm;
    term.querySelectorAll('input').forEach(input => input.required = isTerm);
    document.querySelector('#custom-eval').hidden = title.disabled = isTerm;
    title.required = !isTerm;
    score.disabled = absent.checked;
    score.required = !absent.checked;
  }
  period.addEventListener('change', sync);
  absent.addEventListener('change', sync);
  addEventListener('pageshow', sync);
  sync();
})();
