import { PageHeader } from '../components/PageHeader'

// Stands in for the screens built in the next stages (CVs, offers, skill profile, analyses, Home)
export function PlaceholderPage({ title }: { title: string }) {
  return <PageHeader title={title} description="This page will be added in the next stage." />
}
