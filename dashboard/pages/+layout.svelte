<!-- CUAYO branding over Evidence's default layout (the full top-bar redesign comes later):
     own logo, no "Built with Evidence", no source-query toggles for visitors. -->
<script>
	import '@evidence-dev/tailwind/fonts.css';
	import '../app.css';
	import { EvidenceDefaultLayout } from '@evidence-dev/core-components';
	export let data;
</script>

<EvidenceDefaultLayout
	{data}
	logo="/cuayo-logo.svg"
	homePageName="Overview"
	builtWithEvidence={false}
	neverShowQueries={true}
>
	<slot slot="content" />
</EvidenceDefaultLayout>
