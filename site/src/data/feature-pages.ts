// The copy for each feature page. Every point describes behaviour the app has
// today; check the code before adding one.

export type FeaturePage = {
  title: string;
  lead: string;
  /** What leads the page: an app still, or one of the drawn figures. */
  figure: { kind: "still"; name: string; alt: string } | { kind: "review" } | { kind: "pipeline" };
  points: { title: string; body: string }[];
  /** A second still further down, after the points. */
  still?: { name: string; alt: string; caption: string };
  extra?: "sources";
};

export const featurePages: Record<string, FeaturePage> = {
  discovery: {
    title: "Job boards, discovered rather than curated.",
    lead: "Nobody types a company name. Jobhunt builds its board list from the places companies already publish jobs, then fetches every relevant board in a single run.",
    figure: { kind: "pipeline" },
    points: [
      {
        title: "Harvested from apply links.",
        body: "Every apply URL that passes through carries an ATS token. Harvest mines them, so a company seen once on an aggregator becomes a board of its own.",
      },
      {
        title: "Mined from the Common Crawl index.",
        body: "A bulk backfill reads the public crawl index for Greenhouse, Ashby, Lever and other ATS boards.",
      },
      {
        title: "Seeded from public company lists.",
        body: "The yc-oss list of Y Combinator companies seeds startup boards from their domains. Each guess is checked with one request, and a wrong one is dropped on its first failure.",
      },
      {
        title: "Relevant boards first.",
        body: "A run fetches every board that has ever posted a title you are looking for, plus the aggregator feeds. Check other boards fetches the rest on demand, and a board that turns up a match joins the relevant set.",
      },
      {
        title: "One source failing never fails the run.",
        body: "Each source fetches on its own thread and is stored as soon as it finishes. A source that cannot be reached marks the run degraded, says so, and the rest carry on.",
      },
      {
        title: "Turkey, partly by hand.",
        body: "Discovery rarely finds employers hiring in Turkey, so a short hand-picked list covers them, with Kariyer.net and Techcareer.net alongside.",
      },
    ],
    extra: "sources",
  },
  ranking: {
    title: "Rules first. Then judgement.",
    lead: "Your filters run over the whole corpus for free. Only the jobs that pass go to Claude, which scores each one against your profile and says why in a line.",
    figure: {
      kind: "still",
      name: "run",
      alt: "A finished run: the four phases done, the shortlist summary, and the rank panel with what each rule dropped",
    },
    points: [
      {
        title: "Deterministic filters.",
        body: "Titles, locations, seniority, salary, job age and work model. They cost nothing and run over every job in the corpus.",
      },
      {
        title: "Every drop has a reason.",
        body: "The rank panel counts what each rule dropped. A short shortlist tells you which rule to loosen, not only that the market is quiet.",
      },
      {
        title: "Salary in one currency.",
        body: "Salaries are compared against one exchange-rate snapshot per run. With no rates at all, the salary rule is skipped for that run, and the run says so.",
      },
      {
        title: "The fit gate.",
        body: "Claude scores every job that passed, twenty at a time, until none is left unscored. It runs through the Claude Code CLI, so there is no API key.",
      },
      {
        title: "A bar for each market.",
        body: "YC startups, remote roles and roles in Turkey each have their own bar. Jobs just under it stay on screen as near misses.",
      },
      {
        title: "An unknown is never a rejection.",
        body: "A posting with no salary or no location keeps its place. Missing data is not a reason to drop a job you might want.",
      },
    ],
    still: {
      name: "filters",
      alt: "The search filters page: titles, locations, seniority and salary floor",
      caption: "Search filters, set once and used by every run.",
    },
  },
  tailoring: {
    title: "A CV for each job. Nothing invented.",
    lead: "Pick jobs from the shortlist and each one gets its own folder: a CV cut from your profile for that posting, and a cover letter. A reviewer with fresh context checks every claim before you see it.",
    figure: { kind: "review" },
    points: [
      {
        title: "A strict subset of your master.",
        body: "A tailored CV may reorder, trim and reword what your master CV says. It may not add to it.",
      },
      {
        title: "A reviewer with fresh context.",
        body: "A second pass that never saw the tailoring reads the posting, the master and the new CV, and checks them claim by claim. A fabrication fails the CV; fit is a score, not a gate.",
      },
      {
        title: "Up to three rounds.",
        body: "Findings go back for a fix. A CV still not approved after three rounds is reported as not approved, and its folder is kept for you to finish.",
      },
      {
        title: "A template for each job.",
        body: "Choose which CV template each job in the batch uses. Every tailored CV builds to PDF inside a macOS sandbox.",
      },
      {
        title: "Revise in conversation.",
        body: "Open any CV next to its findings and change it by asking, rather than by editing LaTeX.",
      },
      {
        title: "You send it.",
        body: "Nothing is submitted for you. Mark the job applied once you have, and it never surfaces again.",
      },
    ],
    still: {
      name: "tailoring",
      alt: "A tailoring batch: three jobs, each approved by the reviewer, with rounds and page counts",
      caption: "A tailoring batch, on demo data.",
    },
  },
  "cv-builder": {
    title: "Your CV is data.",
    lead: "Your CV lives as a structured profile and renders through LaTeX templates. Change a line once, and every template and every future tailored CV picks it up.",
    figure: {
      kind: "still",
      name: "profile",
      alt: "The CV builder showing the fictional sample profile, Alex Morgan, with experience entries and a live preview",
    },
    points: [
      {
        title: "A structured profile.",
        body: "Basics, summary, experience, education, projects, skills and languages, edited as fields rather than as LaTeX.",
      },
      {
        title: "Bring in your master.tex.",
        body: "An agent reads your existing master.tex once and fills the profile in. The master.tex itself is never changed.",
      },
      {
        title: "Any template.",
        body: "Render the same profile through any template, previewed with a sample profile. Upload your own LaTeX template and it builds inside a sandbox.",
      },
      {
        title: "A backup before every save.",
        body: "Each save keeps the version before it, never overwritten, ready to restore.",
      },
      {
        title: "One source for tailoring.",
        body: "Tailoring cuts from the profile, so the reviewer always has a single master to trace each claim back to.",
      },
    ],
    still: {
      name: "templates",
      alt: "The templates page with a rendered thumbnail for each CV template",
      caption: "Templates, each previewed with the sample profile.",
    },
  },
  outreach: {
    title: "One message. One person.",
    lead: "From any job on the shortlist, find who posted it or who else works at the company, and draft a LinkedIn message to them. It goes through your own account, when you send it.",
    figure: {
      kind: "still",
      name: "outreach",
      alt: "The outreach drawer open on one shortlist job, with a person, the route to reach them and a drafted message",
    },
    points: [
      {
        title: "Find the right person.",
        body: "The person who posted the job, or others at the company, found through Unipile with your own LinkedIn account.",
      },
      {
        title: "The route is spelled out.",
        body: "An invite, a message to a connection, a free InMail or a paid one. Each person's options are shown before you write a word.",
      },
      {
        title: "Caps you can see.",
        body: "Daily and weekly limits on invites and messages sit below what a person does by hand, and your InMail credits are always on screen. At a cap, the button is disabled and says why.",
      },
      {
        title: "Never in bulk.",
        body: "There is no campaign and no queue to approve. Outreach is one press for one person.",
      },
    ],
  },
};
