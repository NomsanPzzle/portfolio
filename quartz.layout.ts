import { PageLayout, SharedLayout } from "./quartz/cfg"
import * as Component from "./quartz/components"

const isGraphPage = (page: { fileData: { slug?: string } }) => page.fileData.slug === "graph"
// generated pages (skills, projects, graph) have no meaningful date
const isGenerated = (page: { fileData: { slug?: string } }) =>
  ["index", "graph", "projects/index"].includes(page.fileData.slug ?? "")

// components shared across all pages
export const sharedPageComponents: SharedLayout = {
  head: Component.Head(),
  header: [Component.TopNav()],
  afterBody: [],
  // public contact: email and LinkedIn only (same values as data/profile-public.yml)
  footer: Component.Footer({
    links: {
      Email: "mailto:rnomorosa02@gmail.com",
      LinkedIn: "https://www.linkedin.com/in/rodjaym-nomorosa-425a56323/",
    },
  }),
}

// components for pages that display a single page (e.g. a single note)
export const defaultContentPageLayout: PageLayout = {
  beforeBody: [
    Component.ConditionalRender({
      component: Component.Breadcrumbs(),
      condition: (page) => page.fileData.slug !== "index" && !isGraphPage(page),
    }),
    Component.ArticleTitle(),
    Component.ConditionalRender({
      component: Component.ContentMeta(),
      condition: (page) => !isGenerated(page),
    }),
    Component.ConditionalRender({
      component: Component.Graph({
        localGraph: {
          depth: -1,
          scale: 2,
          opacityScale: 3,
          repelForce: 2.5,
          centerForce: 0.15,
          linkDistance: 70,
          showTags: false,
          fontSize: 0.7,
        },
        globalGraph: { showTags: false },
      }),
      condition: isGraphPage,
    }),
  ],
  left: [
    Component.PageTitle(),
    Component.MobileOnly(Component.Spacer()),
    Component.Search(),
    Component.Explorer(),
  ],
  right: [
    Component.ConditionalRender({
      component: Component.Graph({
        localGraph: { showTags: false },
        globalGraph: { showTags: false },
      }),
      condition: (page) => !isGraphPage(page),
    }),
    Component.DesktopOnly(Component.TableOfContents()),
    Component.Backlinks(),
  ],
}

// components for pages that display lists of pages  (e.g. tags or folders)
export const defaultListPageLayout: PageLayout = {
  beforeBody: [
    Component.Breadcrumbs(),
    Component.ArticleTitle(),
    Component.ConditionalRender({
      component: Component.ContentMeta(),
      condition: (page) => !isGenerated(page),
    }),
  ],
  left: [
    Component.PageTitle(),
    Component.MobileOnly(Component.Spacer()),
    Component.Search(),
    Component.Explorer(),
  ],
  right: [],
}
