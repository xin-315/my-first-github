    (function() {
      try {
        var saved = localStorage.getItem("smartstudy_theme");
        if (!saved) {
          localStorage.setItem("smartstudy_theme", "dark");
          document.documentElement.setAttribute("data-theme", "dark");
        } else {
          document.documentElement.setAttribute("data-theme", saved);
        }
      } catch (e) {}
    })();
