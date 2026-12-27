"use strict";

const TOOLKIT_TIPS = {
  "▶ Run": "Runs the tool and shows the result", "▶ Search": "Searches for what you typed", "← Back": "Goes back to the list of problems",
  "CSV": "Downloads the table as a file that opens in Excel. Asks first.", "JSON": "Downloads the table in a format for developers. Asks first.",
  "➕ Add to report": "Keeps this result for the report you will send to a technician", "✓ Added to the report": "It is already in the report",
  "💾 Save report": "Puts everything in one file. It tells you what it contains first.", "💾 Save": "Downloads the file to your computer", "Cancel": "Nothing is saved", "Remove": "Takes it out of the report",
  "Kill": "Closes the program at once. Anything you have not saved is lost. Asks first.", "Close": "Cuts this connection. The program stays open. Asks first.",
  "▶ Start": "Starts capturing the network traffic", "■ Stop": "Stops the capture", "Clear": "Clears everything captured so far",
  "Conversations": "Who talks to whom and how much data passes", "Statistics": "Totals of the capture", "DNS": "Which website names were requested", "HTTP": "Requests to pages without encryption",
  "ferelis.gr": "The Veagle website. Opens in a new tab."
};
startTips(el => {
  if (el.matches(".navitem")) {
    if (el.dataset.screen) return el.dataset.screen === "home" ? "Pick the problem you have and see which tools to open" : "Collect results in one file for the technician";
    const t = TOOLS.find(x => x.id === el.dataset.id);
    return t ? (HELP[t.id] || t.sub) + (t.admin ? " Needs VEAGLE-Admin." : "") : null;
  }
  if (el.matches("th[data-k]")) return "Click to sort by this column";
  if (el.matches("#lang")) return "Switches the Toolkit to Greek";
  if (el.matches("#filter")) return "Type a word and only the rows that contain it stay";
  if (el.matches("#problems .card")) return "Shows which tools to open and in what order";
  return el.matches("button,a") ? TOOLKIT_TIPS[el.textContent.trim()] || null : null;
});
