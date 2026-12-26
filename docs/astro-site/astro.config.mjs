import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import sitemap from '@astrojs/sitemap';
import starlightLinksValidator from 'starlight-links-validator';
import starlightVersions from 'starlight-versions';
import starlightLlmsTxt from 'starlight-llms-txt';
import { pythonHandler } from './node_modules/astro-polyglot/handlers/python.ts';
import { writeMDXPages } from './node_modules/astro-polyglot/core/mdx-generator.ts';

const api = await pythonHandler.generate({
  entryPoints: ['../../src/lifecourse'],
  output: 'api/python',
  basePath: '/lifecourse',
});
// Match the site's directory URLs when Polyglot links modules to their members.
for (const page of api.pages) {
  page.body = page.body.replace(/(\]\(\/lifecourse\/api\/python\/[\w-]+)\)/g, '$1/)');
}
await writeMDXPages(api, 'src/content/docs');

export default defineConfig({
  site: 'https://edithatogo.github.io',
  base: '/lifecourse',
  trailingSlash: 'always',
  integrations: [
    starlight({
      title: 'lifecourse Documentation',
      description: 'Health-economic microsimulation for genomic testing policy analysis',
      logo: {
        src: './src/assets/logo.svg',
        alt: 'lifecourse logo',
      },
      social: [{ icon: 'github', label: 'GitHub', href: 'https://github.com/edithatogo/lifecourse' }],
      editLink: {
        baseUrl: 'https://github.com/edithatogo/lifecourse/edit/main/docs/astro-site/',
      },
      lastUpdated: true,
      plugins: [
        starlightLinksValidator(),
        starlightVersions({
          versions: [
            { slug: 'latest', label: 'latest' },
          ],
        }),
        starlightLlmsTxt({
          full: true,
        }),
      ],
      sidebar: [
        {
          label: 'Start Here',
          items: [
            { label: 'Home', link: '/' },
            { label: 'Getting Started', link: '/getting-started/' },
            { label: 'Usage Guide', link: '/usage/' },
          ],
        },
        {
          label: 'Reference',
          items: [
            { label: 'API Reference', link: '/api-reference/' },
          ],
        },
        { label: 'Python API', items: [{ autogenerate: { directory: 'api/python' } }], collapsed: true },
        {
          label: 'Community',
          items: [
            { label: 'Contributing', link: '/contributing/' },
          ],
        },
      ],
    }),
    sitemap(),
  ],
});
