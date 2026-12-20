// Facts the marketing pages share. Every claim here is something the product
// does today; nothing about users, pricing or scale, because none of that
// exists yet (see PRODUCT.md, "Evidence on hand").

export const product = {
  name: "Jobhunt",
  appHref: "/app",
  description:
    "Jobhunt reads thousands of company job boards, ranks every opening against what you want, and tailors a CV for the jobs you pick, claiming nothing your own CV does not.",
};

export type Feature = {
  slug: string;
  name: string;
  /** One line for the Features menu and the feature index. */
  blurb: string;
  icon: "radar" | "list-filter" | "file-check" | "file-text" | "send";
};

export const features: Feature[] = [
  {
    slug: "discovery",
    name: "Board discovery",
    blurb: "Thousands of company boards, found for you, fetched at once.",
    icon: "radar",
  },
  {
    slug: "ranking",
    name: "Ranking and the fit gate",
    blurb: "Your rules over the whole corpus, then Claude scores what passed.",
    icon: "list-filter",
  },
  {
    slug: "tailoring",
    name: "Tailored CVs",
    blurb: "A CV for each job, checked claim by claim against your master.",
    icon: "file-check",
  },
  {
    slug: "cv-builder",
    name: "CV builder",
    blurb: "Your CV as structured data, rendered through any LaTeX template.",
    icon: "file-text",
  },
  {
    slug: "outreach",
    name: "Outreach",
    blurb: "One LinkedIn message to one person, under caps you can see.",
    icon: "send",
  },
];

/** The job sources the app syncs from, by the name a visitor knows them by. */
export const sources: { name: string; kind: string }[] = [
  { name: "Greenhouse", kind: "ATS boards" },
  { name: "Ashby", kind: "ATS boards" },
  { name: "Lever", kind: "ATS boards" },
  { name: "Workable", kind: "ATS boards" },
  { name: "SmartRecruiters", kind: "ATS boards" },
  { name: "Recruitee", kind: "ATS boards" },
  { name: "Personio", kind: "ATS boards" },
  { name: "LinkedIn", kind: "public job search" },
  { name: "We Work Remotely", kind: "remote feed" },
  { name: "Remotive", kind: "remote feed" },
  { name: "Remote OK", kind: "remote feed" },
  { name: "Arbeitnow", kind: "remote feed" },
  { name: "Jobicy", kind: "remote feed" },
  { name: "Kariyer.net", kind: "Turkey" },
  { name: "Techcareer.net", kind: "Turkey" },
];

/** Everything outside the job boards that the product talks to. */
export const services: { name: string; role: string }[] = [
  { name: "Claude Code", role: "Scores fit, tailors each CV and reviews it, through the claude CLI. No API key." },
  { name: "Common Crawl", role: "The crawl index that board discovery mines for company job boards." },
  { name: "Y Combinator", role: "The public yc-oss company list, which seeds startup boards." },
  { name: "Unipile", role: "Finds people at a company and sends LinkedIn messages through your own account." },
  { name: "LaTeX", role: "Builds every CV to PDF inside a macOS sandbox." },
];

/** A run, phase by phase, in the app's own words. */
export const steps: { phase: string; title: string; body: string }[] = [
  {
    phase: "Sync",
    title: "Every relevant board, fetched at once.",
    body: "ATS boards, remote feeds, LinkedIn and Turkish boards, each source on its own thread. Discovery builds the board list from apply links, public company lists and the Common Crawl index, so you never type a company name.",
  },
  {
    phase: "Rank",
    title: "Your rules, over everything.",
    body: "Titles, locations, seniority and salary run over the whole corpus, free and deterministic. You see what passed, and exactly which rule dropped the rest.",
  },
  {
    phase: "Fit gate",
    title: "Claude scores what passed.",
    body: "Twenty jobs at a time until none is left unscored, each with a one-line reason. Every market has its own bar, and near misses stay on screen.",
  },
  {
    phase: "Shortlist",
    title: "Only open postings reach the list.",
    body: "Each job is checked to be still open before it is shown. A closed one never reaches the list, and the next one moves up.",
  },
  {
    phase: "Tailor",
    title: "A CV for each job you pick.",
    body: "Each job gets its own folder and a CV cut from your profile for that posting. A reviewer with fresh context checks every claim against your master CV, for up to three rounds.",
  },
  {
    phase: "Apply",
    title: "You send it.",
    body: "Nothing reaches an employer without you. Mark a job applied and it never surfaces again, from any source it was posted on.",
  },
];

export const principles: { title: string; body: string }[] = [
  {
    title: "It never applies for you.",
    body: "Nothing reaches an employer without your explicit action, one job at a time. Outreach is one press for one person, never approved in bulk.",
  },
  {
    title: "Nothing invented.",
    body: "A tailored CV is a strict subset of your master, reworded for one posting. A claim the reviewer cannot trace fails the CV, and a gap is reported, not written around.",
  },
  {
    title: "An unknown is never a rejection.",
    body: "A posting with no salary or no location stays in view. A job wrongly dropped is a job you would never see again.",
  },
  {
    title: "It says what happened.",
    body: "Failed, stopped and skipped work is shown with its reason. Nothing unfinished is presented as done.",
  },
];
