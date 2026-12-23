
(function () {
  "use strict";

  const KEY = "ruach.instru.draft.v1";
  const IDS = [
    "instruAbc",
    "instruStyle",
    "instruArrangement",
    "instruTestSeed",
    "ipPresetSel",
    "ipIntensitySel",
    "ipCfgMusic",
    "ipCfgLyrics",
    "ipBackbone",
    "ipVae"
  ];

  const el = id => document.getElementById(id);
  const checks = () =>
    [...document.querySelectorAll("#ipInstChecks input")];

  let restoring = true;
  let previous = "";
  let database;

  function openDB() {
    if (!database) {
      database = new Promise((resolve, reject) => {
        const req = indexedDB.open("RuachInstruDraft", 1);

        req.onupgradeneeded = () => {
          req.result.createObjectStore("files");
        };

        req.onsuccess = () => resolve(req.result);
        req.onerror = () => reject(req.error);
      });
    }
    return database;
  }

  async function audioStore(file, read = false) {
    const db = await openDB();

    return new Promise((resolve, reject) => {
      const tx = db.transaction(
        "files", read ? "readonly" : "readwrite"
      );

      const store = tx.objectStore("files");

      const req = read
        ? store.get("audio")
        : file
          ? store.put(file, "audio")
          : store.delete("audio");

      tx.oncomplete = () => resolve(req.result);
      tx.onerror = () => reject(tx.error);
      tx.onabort = () => reject(tx.error);
    });
  }

  function identity(file) {
    return file
      ? [file.name, file.size, file.lastModified].join("|")
      : "";
  }

  function notice(text) {
    const box = el("instruDraftNotice");
    if (box) box.textContent = text;
  }

  function save() {
    if (restoring) return;

    const fields = {};

    IDS.forEach(id => {
      if (el(id)) fields[id] = el(id).value;
    });

    const data = {
      fields,
      instruments: checks()
        .filter(c => c.checked)
        .map(c => c.value),
      audio: identity(el("instruAudio").files[0]),
      arrangementOpen: !!el("instruArrangementPanel")?.open
    };

    const json = JSON.stringify(data);

    if (json !== previous) {
      try {
        localStorage.setItem(KEY, json);
        previous = json;
      } catch (error) {
        notice("Sauvegarde du brouillon indisponible.");
      }
    }
  }

  async function restore() {
    const audio = el("instruAudio");

    try {
      const data = JSON.parse(localStorage.getItem(KEY) || "null");
      if (!data) return;

      if (data.audio) {
        try {
          const file = await audioStore(null, true);

          if (file && identity(file) === data.audio) {
            const dt = new DataTransfer();
            dt.items.add(file);
            audio.files = dt.files;
            audio.dispatchEvent(
              new Event("change", { bubbles: true })
            );
            notice("Brouillon et audio restaurés.");
          } else {
            notice("Brouillon restauré. Recharge le fichier audio.");
          }
        } catch (error) {
          notice("Recharge le fichier audio manuellement.");
        }
      }

      checks().forEach(c => {
        c.checked = (data.instruments || []).includes(c.value);
      });

      checks().forEach(c => {
        c.dispatchEvent(new Event("change", { bubbles: true }));
      });

      IDS.forEach(id => {
        const field = el(id);
        if (!field || !(id in (data.fields || {}))) return;

        field.value = data.fields[id];

        field.dispatchEvent(
          new Event("input", { bubbles: true })
        );
      });

      if (data.fields && el("instruArrangement")) {
        el("instruArrangement").value =
          data.fields.instruArrangement || "";
      }

      if (el("instruArrangementPanel")) {
        el("instruArrangementPanel").open =
          !!data.arrangementOpen;
      }

    } catch (error) {
      console.warn("INSTRU draft:", error);
    }
  }

  async function init() {
    const audio = el("instruAudio");
    const panel = el("instruProPanel");

    if (!audio || !panel) {
      setTimeout(init, 300);
      return;
    }

    if (el("instruDraftNotice")) return;

    const info = document.createElement("div");
    info.id = "instruDraftNotice";
    info.style.cssText =
      "font-size:11px;color:#4ade80;margin-top:8px";
    info.textContent = "Sauvegarde automatique locale active";
    panel.appendChild(info);

    await restore();
    restoring = false;
    save();

    audio.addEventListener("change", async () => {
      if (restoring) return;

      save();

      try {
        await audioStore(audio.files[0] || null);
        notice("Brouillon et audio sauvegardés localement.");
      } catch (error) {
        notice("Brouillon sauvegardé, audio non sauvegardé.");
      }
    });

    document.addEventListener("input", () => {
      setTimeout(save, 0);
    });

    document.addEventListener("change", () => {
      setTimeout(save, 0);
    });

    setInterval(save, 750);
    window.addEventListener("pagehide", save);
  }

  if (document.readyState === "complete") {
    init();
  } else {
    window.addEventListener("load", init, { once: true });
  }
})();
