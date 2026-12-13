export const SITE_TITLE = 'Geoff Coyner';
export const SITE_DESCRIPTION =
	'Geoff Coyner writes about data science and AI, work, investing, flying, and life.';

export const LINKS = {
	linkedin: 'https://www.linkedin.com/in/geoffrey-coyner/',
	github: 'https://github.com/gdc3000',
};

// Every post names one or more of these. The key is the URL slug; add a topic here before a post uses it.
export const TOPICS = {
	'ai-data': 'AI and data',
	work: 'Work',
	investing: 'Investing',
	flying: 'Flying',
	life: 'Life',
} as const;

export type Topic = keyof typeof TOPICS;
export const TOPIC_KEYS = Object.keys(TOPICS) as [Topic, ...Topic[]];
