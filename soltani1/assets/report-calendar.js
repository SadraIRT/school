(() => {
  const dialog = document.querySelector('#report-calendar');
  if (!dialog || !dialog.showModal) return;
  const dateFormat = options => new Intl.DateTimeFormat('fa-IR-u-ca-persian', {timeZone:'UTC',...options});
  const full = dateFormat({weekday:'long',day:'numeric',month:'long',year:'numeric'});
  const brief = dateFormat({day:'numeric',month:'long',year:'numeric'});
  const monthLabel = dateFormat({month:'long',year:'numeric'});
  const dayLabel = dateFormat({day:'numeric'});
  const numeric = new Intl.DateTimeFormat('en-u-ca-persian-nu-latn',{day:'numeric',timeZone:'UTC'});
  const fromISO = value => new Date(value+'T12:00:00Z');
  const iso = date => date.toISOString().slice(0,10);
  const offset = (date,count) => new Date(date.getTime()+count*86400000);
  const monthStart = date => offset(date,1-Number(numeric.format(date)));
  const nextMonth = start => monthStart(offset(start,32));
  const session = document.querySelector('#id_date'), due = document.querySelector('#id_due');
  const today = fromISO(dialog.dataset.today);
  const grid = dialog.querySelector('.cal-grid');
  let current, trigger, cursor;
  function allowed(date) { return current !== due || !session.value || iso(date) >= session.value; }
  function quick(key) {
    if (key === 'clear') return null;
    if (key === 'week') return offset(session.value ? fromISO(session.value) : today,7);
    return key === 'tomorrow' ? offset(today,1) : today;
  }
  function paint(focus = true) {
    const first = monthStart(cursor), next = nextMonth(first);
    dialog.querySelector('#cal-month').textContent = monthLabel.format(first);
    grid.replaceChildren();
    for (let index=0; index<(first.getUTCDay()+1)%7; index++) grid.append(document.createElement('span'));
    for (let date=first; date<next; date=offset(date,1)) {
      const button = document.createElement('button'), value=iso(date);
      button.type='button'; button.dataset.value=value; button.textContent=dayLabel.format(date);
      button.setAttribute('aria-label',full.format(date));
      button.setAttribute('aria-pressed',String(value === current.value));
      if (value === iso(today)) button.setAttribute('aria-current','date');
      button.tabIndex=value === iso(cursor) ? 0 : -1;
      button.disabled=!allowed(date);
      grid.append(button);
    }
    dialog.querySelector('[data-month="-1"]').disabled=!allowed(offset(first,-1));
    dialog.querySelectorAll('[data-quick]').forEach(button => {
      const key=button.dataset.quick;
      button.hidden=current !== due && ['clear','week'].includes(key);
      button.disabled=key !== 'clear' && !allowed(quick(key));
    });
    if (focus) grid.querySelector('[tabindex="0"]')?.focus({preventScroll:true});
  }
  function finish(date) {
    current.value=date ? iso(date) : '';
    current.dispatchEvent(new Event('change',{bubbles:true}));
    dialog.close();
  }
  function shiftMonth(step) {
    const first=monthStart(cursor);
    const start=step>0 ? nextMonth(first) : monthStart(offset(first,-1));
    const last=offset(nextMonth(start),-1);
    if (!allowed(last)) return;
    const target=offset(start,Math.min(Number(numeric.format(cursor)),Number(numeric.format(last)))-1);
    cursor=allowed(target) ? target : fromISO(session.value);
    paint();
  }
  [session,due].forEach(field => {
    const label=document.querySelector('label[for="'+field.id+'"]');
    const button=document.createElement('button');
    button.type='button'; button.className='cal-trigger'; button.id=field.id+'-pick';
    button.setAttribute('aria-haspopup','dialog');button.setAttribute('aria-controls',dialog.id);
    const content=document.createElement('span');
    const icon=document.createElementNS('http://www.w3.org/2000/svg','svg');
    icon.setAttribute('class','glyph'); icon.setAttribute('aria-hidden','true');
    const use=document.createElementNS(icon.namespaceURI,'use');use.setAttribute('href','/assets/icons.svg#exams');icon.append(use);
    button.append(icon,content);field.after(button);
    field.type='hidden'; label.htmlFor=button.id;
    function refresh() {
      content.textContent=field.value ? brief.format(fromISO(field.value)) : 'انتخاب تاریخ';
      button.setAttribute('aria-label',label.textContent+' '+content.textContent);
    }
    field.addEventListener('change',refresh); refresh();
    button.addEventListener('click',() => {
      current=field;trigger=button;
      cursor=field.value ? fromISO(field.value) : today;
      if (!allowed(cursor)) cursor=fromISO(session.value);
      dialog.querySelector('#calendar-label').textContent=label.textContent.replace(/[:：]$/,'');
      paint(false);dialog.showModal();grid.querySelector('[tabindex="0"]')?.focus();
    });
  });
  grid.addEventListener('keydown',event => {
    const deltas={ArrowRight:-1,ArrowLeft:1,ArrowDown:7,ArrowUp:-7};
    if (event.key==='PageDown' || event.key==='PageUp') {
      event.preventDefault();shiftMonth(event.key==='PageDown'?1:-1);
    } else if (Object.hasOwn(deltas,event.key)) {
      event.preventDefault();
      const next=offset(cursor,deltas[event.key]);if (allowed(next)) {cursor=next;paint();}
    }
  });
  dialog.addEventListener('click',event => {
    const button=event.target.closest('button');
    if (!button) {
      if (event.target===dialog) {
        const box=dialog.getBoundingClientRect();
        if (event.clientX<box.left || event.clientX>box.right || event.clientY<box.top || event.clientY>box.bottom) dialog.close();
      }
      return;
    }
    if (button.dataset.value) finish(fromISO(button.dataset.value));
    else if (button.dataset.month) shiftMonth(Number(button.dataset.month));
    else if (button.dataset.quick) finish(quick(button.dataset.quick));
    else if (button.classList.contains('cal-close')) dialog.close();
  });
  dialog.addEventListener('close',()=>trigger?.focus({preventScroll:true}));
})();
