const icons = {
  eye:'M2 12Q12 -4 22 12Q12 28 2 12Z M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
  down:'M6 9l6 6 6-6', right:'M9 6l6 6-6 6', arrow:'M4 12h16m-6-6 6 6-6 6',
  back:'M20 12H4m6-6-6 6 6 6', close:'M6 6l12 12M6 18 18 6',
  menu:'M3 6h18M3 12h18M3 18h18',
  search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0m-2 5 6 6',
  clock:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 7v5l3 2',
  calendar:'M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2ZM3 10h18M8 3v4m8-4v4M8 15h2m4 0h2',
  results:'M4 3v18h17M9 16v-5m5 5V5m5 11V8',
  controls:'M4 7h5m4 0h7M4 17h9m4 0h3M9 4v6m8 4v6',
  check:'m4 12 5 5L20 6', sort:'M8 20V4L4 8m12-4v16l4-4',
  info:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 11v5M12 8v.2'
};
export function Icon({name}:{name:keyof typeof icons}) {
  return <svg className={"i-"+name} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
    strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={icons[name]}/></svg>
}
export function Mark() {
  return <svg viewBox="0 0 36 36" aria-hidden="true">
    <path fill="#174ea6" d="M1 18 10 13V34H1z"/><path fill="#2868d7" d="M14 10 23 5V34H14z"/>
    <path fill="#174ea6" d="M27 5 36 0V34H27z"/>
  </svg>
}
