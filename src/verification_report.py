"""Generate the private final review and a checklist for the optional bonus."""
import json
from documents import Book
from model import OUT


def create():
    data=json.loads((OUT/'budget_benchmarks.json').read_text())
    b=Book('Centerland_Final_Verification.pdf','Final verification')
    b.page('Review / Official criteria','Where a strong competitor could beat this entry',
           'Ten-slide submission, official 334-region planner. The right column states the strongest plausible challenge as well as the response. It assigns no competition scores.')
    b.table(['Criterion','Visible evidence','Challenge and response'],[
        ['Quantitative performance','2, 4–6. $55.560bn total and $8.956bn net expected saving.','A rival may demonstrate lower full-catalogue cost. A22 prices incremental avoidance and requires annual feasibility.'],
        ['Risk management','3, 8–10. Source omission, uncertainty bands, downside and policy switching.','Better calibration or recovery evidence would strengthen the scenario weights. Keep the forecast and simulations conditional.'],
        ['Feasibility','5–7, 9. Exact cash flows, named civil sites, and binding contracts.','A competitor could document implementation lead times in greater depth. Use the case schedule and show the $48m recurring margin.'],
        ['Communication skills','1. A working interface alongside a matched timing comparison.','Dense forecasts and ledger require careful reading. Lead with the $396m decision difference and $8.96bn main-case result.'],
        ['Reasoning skills','2, 6–8. Hospitals, opportunity cost, consent and intelligence fees.','Asset losses exclude health, displacement and pollution. Treat hospitals as a protected allocation and separate refinery revenue from welfare.'],
        ['Technical skills','1, 3–5, 8–10. Executable solver, double map reading and simulation.','A broader solver could improve portfolio coverage. Use the certified civil scope and test the live one-year budget input.'],
        ['Creativity and innovation','1, 8–9. Timing, intelligence priced inside the budget, and contract flexibility.','A strong spreadsheet could reproduce each result. The reusable system tests both policies consistently across budgets, maps and forecasts.'],
    ],[103,168,225])
    b.p('Question coverage: forecast 3, procurement 2 and 5, diplomacy and refinery 7, financing 5–6 and 9, economic loss 2 and 4–5, uncertainty 1 and 8–10.')
    b.page('Review / Checks and bonus','What can be defended at submission','All dollar figures use US dollars. The verified policy is conditional on the published assumptions.')
    b.h('Numerical tests')
    b.p('The official map and the independent printed-map reconstruction agree on the same 22 sites. Five $1.452bn payments sum to $7.260bn. Adding $48.30039bn of expected damage gives $55.56039bn. The protected hospital appropriation remains $1bn annually. Separate planner, regression, browser and numerical suites check the release.')
    b.h('What the new experiment proves')
    b.p(f"The $250m first-year cut saves ${1000*data[3]['gain']:.3f}m when later starts are allowed. The $100m cut saves ${1000*data[2]['gain']:.3f}m. The official and half-risk cases tie after the early-start control is allowed to mix payment terms. A flat $100m annual cut also ties. This isolates an intertemporal budget effect.")
    b.h('Rules and contribution')
    b.p('Case page 4 explicitly permits AI. The 2 December instructions permit a separate appendix and optional simulator screenshots. The EWC AI Assistant said on 29 November that links could be included in the appendix. A human organiser’s separate confirmation of those links was not established. The entrant set the project priorities and requested revisions. ChatGPT materially assisted with analysis, programming, validation and writing.')
    b.h('Optional five-point bonus')
    b.p('Reply to the organiser’s 2 December email using an actual photo of yourself working on the case, since this is a solo entry. Add an honest short reflection and follow the EWC accounts on the three platforms listed in the email where you are able to do so. State any age or access limitations plainly. Include usernames that differ substantially from your name. Review the photo for private information before sending.')
    b.p('Reflection prompt: “I found [specific part you actually worked on or reviewed] interesting because [your reason]. One thing I changed my mind about was [your real takeaway].” Replace both prompts with your experience. Report social follows only after completing them.')
    b.save()


if __name__ == '__main__':
    create()
