const $ = (s) => document.querySelector(s);
const all = (s) => [...document.querySelectorAll(s)];
const bilingual = all("[data-bn]").map((node) => [
  node,
  node.textContent.replace(/\s+/g, " "),
]);
const photos = [
  ["Newlyweds walking through a sunlit field", "সোনালি মাঠে হাঁটছেন নবদম্পতি"],
  ["A wedding bouquet in the evening light", "বিকেলের আলোয় ফুলের তোড়া"],
  ["Newlyweds surrounded by falling petals", "ফুলের পাপড়ির মাঝে নবদম্পতি"],
  ["A couple under palm trees", "পামগাছের নিচে নবদম্পতি"],
  ["A bride and groom beside a vintage van", "পুরোনো গাড়ির পাশে বর ও কনে"],
];
const buttons = all(".thumbs button");
let bn = false,
  frame = 0,
  step = 2,
  windows = /Win/.test(navigator.platform);
const text = (en, local) => (bn ? local : en);
const label = (selector, en, local) =>
  $(selector).setAttribute("aria-label", text(en, local));
const toast = (message) => {
  clearTimeout(toast.timer);
  $("#toast").textContent = message;
  toast.timer = setTimeout(() => ($("#toast").textContent = ""), 2500);
};
function describePhoto() {
  $("#frame").alt = text(...photos[frame]);
  buttons.forEach((b, i) => {
    b.setAttribute("aria-pressed", i === frame);
    b.setAttribute("aria-label", text(...photos[i]));
  });
  $("#current").textContent = String(frame + 1).padStart(2, "0");
}
let requested = 0;
async function choose(index) {
  requested = (index + photos.length) % photos.length;
  const target = requested;
  const preload = new Image();
  preload.src = "assets/frame-" + (target + 1) + ".webp";
  try {
    await preload.decode();
  } catch {
    if (requested === target)
      toast(text("Image unavailable", "ছবিটি পাওয়া যায়নি"));
    return;
  }
  if (requested !== target) return;
  frame = target;
  $("#frame").src = preload.src;
  $("#frame").dataset.frame = frame + 1;
  describePhoto();
}
buttons.forEach((button, i) => (button.onclick = () => choose(i)));
$("#prev").onclick = () => choose(requested - 1);
$("#next").onclick = () => choose(requested + 1);
$(".gallery").onkeydown = (e) => {
  if (e.key === "ArrowRight" || e.key === "ArrowLeft") {
    choose(requested + (e.key === "ArrowRight" ? 1 : -1));
    buttons[requested].focus();
  }
};
function menu(open) {
  $("#nav").classList.toggle("open", open);
  $("#menu").setAttribute("aria-expanded", open);
  $("#menu use").setAttribute("href", open ? "#i-x" : "#i-menu");
}
$("#menu").onclick = () => menu(!$("#nav").classList.contains("open"));
document.addEventListener("click", (e) => {
  if (!e.target.closest("#menu")) menu(false);
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && $("#nav").classList.contains("open")) {
    menu(false);
    $("#menu").focus();
  }
});
const steps = all(".step button");
function showStep(index) {
  step = index;
  const current = steps[index];
  steps.forEach((button, i) => {
    button.setAttribute("aria-expanded", i === index);
    button.nextElementSibling.hidden = i !== index;
  });
  const title = current.querySelector("[data-bn]").textContent;
  $("#zoom img").src = "assets/tour/" + current.dataset.name + ".jpg";
  $("#zoom img").alt = title;
  $("#stepLabel").textContent = "0" + (index + 1) + " / 06  ·  " + title;
}
steps.forEach((b, i) => (b.onclick = () => showStep(i)));
const dialog = $("dialog");
$("#zoom").onclick = () => {
  const img = $("#zoom img");
  $("dialog img").src = img.src;
  $("dialog img").alt = img.alt;
  dialog.showModal();
  dialog.scrollLeft = (dialog.scrollWidth - dialog.clientWidth) / 2;
};
$("#close").onclick = () => dialog.close();
dialog.onclick = (e) => {
  if (e.target === dialog) dialog.close();
};
function platform(win) {
  windows = win;
  all("[data-platform]").forEach((b) =>
    b.setAttribute("aria-pressed", windows === (b.dataset.platform === "win")),
  );
  $("#location").textContent = windows
    ? "%USERPROFILE%\\.agents\\skills\\"
    : "~/.agents/skills/";
  const path = windows ? "D:\\Photos\\Wedding" : "~/Pictures/Wedding";
  $("#example").textContent = text(
    '$sequoia Scan "' +
      path +
      '" as a new project and summarize the groups. Leave all keep decisions to me.',
    '$sequoia "' +
      path +
      '" ফোল্ডারটি নতুন প্রজেক্টে স্ক্যান করে গ্রুপের হিসাব দাও। কোন ছবি রাখব আমি ঠিক করব।',
  );
}
all("[data-platform]").forEach(
  (b) => (b.onclick = () => platform(b.dataset.platform === "win")),
);
all(".snippet button").forEach(
  (button) =>
    (button.onclick = async () => {
      const code = button.previousElementSibling;
      try {
        await navigator.clipboard.writeText(code.textContent);
        toast(text("Copied", "কপি হয়েছে"));
      } catch {
        const range = document.createRange();
        range.selectNodeContents(code);
        getSelection().removeAllRanges();
        getSelection().addRange(range);
        toast(
          text("Text selected. Use Copy.", "লেখা বাছাই করা হয়েছে। কপি করুন।"),
        );
      }
    }),
);
function translate(local) {
  bn = local;
  document.documentElement.lang = bn ? "bn" : "en";
  document.title = text(
    "Sequoia — Local photo culling for photographers",
    "Sequoia — নিজের কম্পিউটারে ছবি বাছাই",
  );
  bilingual.forEach(
    ([node, en]) => (node.textContent = text(en, node.dataset.bn)),
  );
  $("#lang span").textContent = text("বাংলা", "English");
  $("#lang").lang = text("bn", "en");
  label("#menu", "Menu", "মেনু");
  label(".gallery", "Wedding photo gallery", "বিয়ের ছবির গ্যালারি");
  label("#prev", "Previous photo", "আগের ছবি");
  label("#next", "Next photo", "পরের ছবি");
  label("#zoom", "Enlarge screenshot", "স্ক্রিনশট বড় করে দেখুন");
  label("#close", "Close", "বন্ধ করুন");
  label("dialog", "Screenshot", "স্ক্রিনশট");
  $(".scoring img").alt = text(
    "Sequoia dashboard with quality scores",
    "ছবির স্কোরসহ Sequoia ড্যাশবোর্ড",
  );
  all(".snippet button").forEach((b, i) =>
    b.setAttribute(
      "aria-label",
      text(
        ["Copy path", "Copy prompt", "Copy example"][i],
        ["পথ কপি করুন", "প্রম্পট কপি করুন", "উদাহরণ কপি করুন"][i],
      ),
    ),
  );
  showStep(step);
  describePhoto();
  platform(windows);
}
$("#lang").onclick = () => {
  translate(!bn);
  try {
    localStorage.setItem("sequoia-language", document.documentElement.lang);
  } catch {}
};
let preferred = false;
try {
  preferred = localStorage.getItem("sequoia-language") === "bn";
} catch {}
translate(preferred);
