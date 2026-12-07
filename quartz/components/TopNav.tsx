import { pathToRoot } from "../util/path"
import { QuartzComponent, QuartzComponentConstructor, QuartzComponentProps } from "./types"
import { classNames } from "../util/lang"

// Links are relative to the current page so they work under the /portfolio subpath.
const TopNav: QuartzComponent = ({ fileData, displayClass }: QuartzComponentProps) => {
  const base = pathToRoot(fileData.slug!)
  const slug = fileData.slug ?? ""
  const links = [
    { text: "Skills", href: `${base}/`, active: slug === "index" },
    { text: "Graph", href: `${base}/graph`, active: slug === "graph" },
    { text: "Projects", href: `${base}/projects/`, active: slug.startsWith("projects/") },
    { text: "Résumé (PDF)", href: `${base}/static/resume.pdf`, active: false },
  ]
  return (
    <nav class={classNames(displayClass, "pf-topnav")}>
      {links.map((l) => (
        <a href={l.href} class={l.active ? "active" : ""}>
          {l.text}
        </a>
      ))}
    </nav>
  )
}

TopNav.css = `
.pf-topnav {
  display: flex;
  gap: 1.25rem;
  flex-wrap: wrap;
  padding: 0.5rem 0;
  border-bottom: 1px solid var(--lightgray);
}
.pf-topnav a {
  color: var(--darkgray);
  font-weight: 600;
  text-decoration: none;
}
.pf-topnav a.active,
.pf-topnav a:hover {
  color: #f59e0b;
}
`

export default (() => TopNav) satisfies QuartzComponentConstructor
