import { PageHeader } from '../components/PageHeader'

// Stands in for the screens built in the next stage (Home, analyses, analysis result)
export function PlaceholderPage({ title }: { title: string }) {
  return <PageHeader title={title} description="This page will be added in the next stage." />
}
