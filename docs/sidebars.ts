import type {SidebarsConfig} from '@docusaurus/plugin-content-docs';

const sidebars: SidebarsConfig = {
  mainSidebar: [
    'intro',
    {
      type: 'category',
      label: 'Produto',
      items: [
        'produto/product-brief',
        'produto/prd',
        'produto/epics-stories',
        'produto/plano-original',
      ],
    },
    {
      type: 'category',
      label: 'Arquitetura',
      items: [
        'arquitetura/arquitetura',
        'arquitetura/docs-tecnica',
      ],
    },
    {
      type: 'category',
      label: 'Negocio',
      items: [
        'negocio/pricing',
        'negocio/simulador',
        'negocio/fiscal',
      ],
    },
    {
      type: 'category',
      label: 'Deploy',
      items: [
        'deploy/guia-deploy',
      ],
    },
  ],
};

export default sidebars;
