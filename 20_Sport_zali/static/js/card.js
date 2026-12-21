const API_URL = "/api/classes/?upcoming=true";
const WEEKDAYS = ["Yakshanba", "Dushanba", "Seshanba", "Chorshanba", "Payshanba", "Juma", "Shanba"];

function pad(number) {
  return String(number).padStart(2, "0");
}

function renderItem(lesson) {
  const start = new Date(lesson.starts_at);
  const minutes = Math.round((new Date(lesson.ends_at) - start) / 60000);
  const card = el("article", `slot kind-${lesson.kind}`);
  const timeLine = el("p", "time", `${pad(start.getHours())}:${pad(start.getMinutes())}`);
  timeLine.append(el("span", "", `${minutes} daq`));
  const places = el("div", "places");
  places.style.setProperty("--fill", `${Math.round((lesson.free_places / lesson.capacity) * 100)}%`);
  places.append(el("i"));
  const free = el("p", "free", "Bo'sh joy: ");
  free.append(el("b", "", lesson.free_places), ` / ${lesson.capacity}`);
  card.append(timeLine, el("h3", "", lesson.workout_name), el("p", "meta", `${lesson.trainer_name} · ${lesson.room_display}`), places, free);
  return card;
}

// Mashg'ulotlar kunlar bo'yicha ustunlarga ajratiladi
function renderList(box, items) {
  const days = new Map();
  items.forEach((lesson) => {
    const start = new Date(lesson.starts_at);
    const key = start.toDateString();
    if (!days.has(key)) {
      const column = el("section", "day");
      const title = el("h2", "", WEEKDAYS[start.getDay()]);
      title.append(el("small", "", `${pad(start.getDate())}.${pad(start.getMonth() + 1)}`));
      column.append(title);
      days.set(key, column);
    }
    days.get(key).append(renderItem(lesson));
  });
  box.replaceChildren(...days.values());
}
