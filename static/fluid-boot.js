try {
  const mode = localStorage.getItem("orysa-fluid");
  if (mode === "calm" || mode === "fluid" || mode === "lively" || mode === "off")
    document.documentElement.dataset.fluid = mode;
} catch (e) {}
