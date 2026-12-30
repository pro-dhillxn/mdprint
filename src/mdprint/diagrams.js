async () => {
  const technical = document.body.classList.contains("technical");
  const ink = technical ? "#164760" : "#262626";
  const fill = technical ? "#eef6fa" : "#f7f7f7";
  mermaid.initialize({
    startOnLoad: false,
    securityLevel: "strict",
    suppressErrorRendering: true,
    theme: "base",
    fontFamily: "Noto Sans, sans-serif",
    themeVariables: {
      primaryColor: fill, primaryBorderColor: ink, primaryTextColor: ink,
      secondaryColor: "white", tertiaryColor: "#fafafa",
      lineColor: ink, edgeLabelBackground: "white",
      actorBkg: fill, actorBorder: ink, actorTextColor: ink,
      signalColor: ink, signalTextColor: ink, labelTextColor: ink,
      noteBkgColor: fill, noteTextColor: ink, noteBorderColor: ink,
    },
    flowchart: { curve: "linear", padding: 10, nodeSpacing: 35, rankSpacing: 48 },
    sequence: { mirrorActors: false, actorMargin: 22, height: 45, messageMargin: 25 },
  });
  const figures = document.querySelectorAll("figure.mermaid");
  for (const [i, figure] of figures.entries()) {
    const source = figure.textContent;
    try {
      const { svg } = await mermaid.render("diagram" + i, source);
      figure.innerHTML = svg;
      // Don't squeeze tall diagrams into half a page at the cost of tiny labels.
      const height = figure.querySelector("svg").viewBox.baseVal.height;
      figure.style.setProperty("--legible", (height * 0.62) + "px");
    } catch (err) {
      return "Mermaid diagram " + (i + 1) + ": " + err.message;
    }
  }
  return null;
}
