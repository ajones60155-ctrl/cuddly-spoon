import { useEffect, useMemo, useState } from 'react';
import './App.css';

const PAYPAL_BUSINESS_EMAIL = 'ajones60155@gmail.com';
const PAYPAL_CURRENCY = 'USD';
const ADMIN_OWNER_USERNAME = import.meta.env.VITE_ADMIN_OWNER_USERNAME || 'Anthony Jones';
const GA_MEASUREMENT_ID = import.meta.env.VITE_GA_MEASUREMENT_ID || '';
const META_PIXEL_ID = import.meta.env.VITE_META_PIXEL_ID || '';
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ||
  (typeof window !== 'undefined' && window.location.hostname !== 'localhost'
    ? window.location.origin
    : 'http://localhost:8787');

const WEB_BASE_URL =
  typeof window === 'undefined' ? 'http://localhost:3000' : window.location.origin;

const FREE_RESELL_PRODUCTS = [
  {
    id: 'reels-hook-pack',
    name: '500 Viral Reels Hook Prompts',
    niche: 'Marketing',
    format: 'PDF/CSV',
    rights: 'PLR',
    sourceCost: '$0',
    demand: 'Very High',
    dailyNeed: 'Content creators post every day and need fresh hook ideas.',
    suggestedPrice: 9,
    deliveryAsset: 'https://example.com/downloads/reels-hook-pack.zip',
    source: 'https://www.idplr.com/',
    description:
      'Ready-to-use short-form content hooks for TikTok, Reels, and Shorts creators.'
  },
  {
    id: 'canva-story-pack',
    name: 'Canva Story + Carousel Templates',
    niche: 'Business',
    format: 'Canva',
    rights: 'PLR',
    sourceCost: '$0',
    demand: 'High',
    dailyNeed: 'Small brands need daily posting assets to stay visible online.',
    suggestedPrice: 11,
    deliveryAsset: 'https://example.com/downloads/canva-story-pack.zip',
    source: 'https://www.canva.com/templates/',
    description:
      'Editable visual pack for social content, promos, and audience growth campaigns.'
  },
  {
    id: 'notion-daily-planner',
    name: 'Daily Planner + Habit Tracker Notion Kit',
    niche: 'Productivity',
    format: 'Notion',
    rights: 'PLR',
    sourceCost: '$0',
    demand: 'Very High',
    dailyNeed: 'People use planning and habit systems every day.',
    suggestedPrice: 12,
    deliveryAsset: 'https://example.com/downloads/notion-daily-planner.zip',
    source: 'https://gumroad.com/discover?query=notion&price=free',
    description:
      'Daily routines dashboard with planner pages, trackers, and reusable templates.'
  },
  {
    id: 'resume-cover-bundle',
    name: 'Resume + Cover Letter Toolkit',
    niche: 'Career',
    format: 'DOCX/PDF',
    rights: 'PLR',
    sourceCost: '$0',
    demand: 'High',
    dailyNeed: 'Job seekers are always looking for better application documents.',
    suggestedPrice: 9,
    deliveryAsset: 'https://example.com/downloads/resume-cover-bundle.zip',
    source: 'https://www.idplr.com/',
    description: 'Modern resume templates, copy prompts, and cover letter formulas.'
  },
  {
    id: 'budget-sheet-pack',
    name: 'Personal Budget Spreadsheet Pack',
    niche: 'Finance',
    format: 'XLSX/Google Sheets',
    rights: 'PLR',
    sourceCost: '$0',
    demand: 'High',
    dailyNeed: 'Daily expense tracking and monthly budgeting are recurring needs.',
    suggestedPrice: 8,
    deliveryAsset: 'https://example.com/downloads/budget-sheet-pack.zip',
    source: 'https://docs.google.com/spreadsheets/',
    description:
      'Budget planner, debt tracker, savings dashboard, and spending category templates.'
  },
  {
    id: 'thumbnail-asset-vault',
    name: 'YouTube Thumbnail Asset Vault',
    niche: 'Design',
    format: 'PNG/SVG',
    rights: 'PLR',
    sourceCost: '$0',
    demand: 'High',
    dailyNeed: 'Creators publish frequently and need new visual assets each day.',
    suggestedPrice: 10,
    deliveryAsset: 'https://example.com/downloads/thumbnail-asset-vault.zip',
    source: 'https://pixabay.com/',
    description:
      'Icons, overlays, and cutout graphics optimized for high-CTR thumbnail designs.'
  },
  {
    id: 'podcast-audio-pack',
    name: 'Podcast Intro + Audio Effects Pack',
    niche: 'Audio',
    format: 'WAV/MP3',
    rights: 'PLR',
    sourceCost: '$0',
    demand: 'Medium',
    dailyNeed: 'Podcasters and video editors need reusable audio elements regularly.',
    suggestedPrice: 7,
    deliveryAsset: 'https://example.com/downloads/podcast-audio-pack.zip',
    source: 'https://freesound.org/',
    description:
      'Royalty-free podcast and video audio snippets with intro/outro sound elements.'
  },
  {
    id: 'belly-fat-reset-blueprint',
    name: 'Stubborn Belly Fat Reset Blueprint',
    niche: 'Fitness',
    format: 'PDF + Meal Planner',
    rights: 'PLR',
    sourceCost: '$0',
    demand: 'Very High',
    dailyNeed: 'People look for practical fat-loss plans they can follow every day.',
    suggestedPrice: 11,
    deliveryAsset: 'https://example.com/downloads/belly-fat-reset-blueprint.zip',
    source: 'https://www.idplr.com/',
    description:
      'A step-by-step fitness and nutrition guide focused on reducing stubborn belly fat with routines, meal structure, and tracking tools.'
  }
];

const SOCIAL_PROOF = [
  {
    id: 'review-1',
    quote:
      'I launched my first digital offer in one weekend. The ready-made assets saved me weeks of work.',
    author: 'Maya, Creator'
  },
  {
    id: 'review-2',
    quote:
      'The pricing and demand scores helped me pick products that people actually buy every week.',
    author: 'Jordan, Side-Hustle Seller'
  },
  {
    id: 'review-3',
    quote:
      'I connected PayPal links across my profiles and started collecting payments fast.',
    author: 'Rae, Freelance Marketer'
  }
];

const TRUST_SIGNALS = [
  {
    id: 'trust-1',
    title: 'Instant digital delivery',
    detail: 'Buyers get direct access immediately after checkout.'
  },
  {
    id: 'trust-2',
    title: 'Secure PayPal checkout',
    detail: 'Payments route through trusted PayPal links with fast confirmation.'
  },
  {
    id: 'trust-3',
    title: 'Resell-ready catalog',
    detail: 'Products are positioned for rebrand, resale, and fast market launch.'
  }
];

const QUICK_START_STEPS = [
  {
    id: 'step-1',
    title: 'Choose a proven product',
    detail: 'Start with a digital offer that already matches active demand.'
  },
  {
    id: 'step-2',
    title: 'Share the checkout link',
    detail: 'Post it on social, landing pages, or anywhere your buyers already are.'
  },
  {
    id: 'step-3',
    title: 'Convert and capture leads',
    detail: 'Track buyer actions, collect emails, and build repeat sales momentum.'
  }
];

const EVENT_LABELS = {
  page_view: 'Page Views',
  product_checkout_click: 'Checkout Clicks',
  quick_view_open: 'Quick Views',
  lead_capture: 'Lead Captures',
  catalog_search: 'Searches',
  catalog_filter: 'Filter Taps'
};

const FAQS = [
  {
    id: 'faq-1',
    question: 'How fast do buyers receive the product?',
    answer:
      'Delivery is instant through your checkout link. With SMTP configured, buyers also receive an email receipt and download link.'
  },
  {
    id: 'faq-2',
    question: 'Can I edit and rebrand these products?',
    answer:
      'Yes. All products in this store are listed with PLR rights so you can edit, rebrand, and resell.'
  },
  {
    id: 'faq-3',
    question: 'Can I sell on multiple platforms at once?',
    answer:
      'Yes. Use cross-platform PayPal automation links for social bios, website buttons, and external marketplaces.'
  },
  {
    id: 'faq-4',
    question: 'Do I need coding experience to launch?',
    answer:
      'No. You can launch with the built-in storefront exporter and generated payment links.'
  }
];

const escapeHtml = (value) =>
  value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');

const getDemandScore = (demand) => {
  if (demand === 'Very High') {
    return 95;
  }

  if (demand === 'High') {
    return 82;
  }

  return 68;
};

const fmtMoney = (value) => `$${Number(value || 0).toFixed(2)}`;

const applyPriceOverrides = (products, overrides) =>
  products.map((item) => {
    const rawOverride = overrides?.[item.id];
    const parsedOverride = Number.parseFloat(rawOverride);

    if (Number.isFinite(parsedOverride) && parsedOverride > 0) {
      return {
        ...item,
        suggestedPrice: Number(parsedOverride.toFixed(2))
      };
    }

    return item;
  });

const defaultFunnel = {
  visits: 0,
  checkoutClicks: 0,
  sales: 0,
  conversionRate: 0,
  checkoutRate: 0
};

const BUNDLE_OFFERS = [
  {
    id: 'creator-growth-bundle',
    name: 'Creator Growth Bundle',
    includes: 'Hooks + Canva Templates + Thumbnail Assets',
    price: 19
  },
  {
    id: 'productivity-stack-bundle',
    name: 'Productivity Stack Bundle',
    includes: 'Notion Planner + Budget Sheets + Resume Toolkit',
    price: 24
  }
];

const EMAIL_SEQUENCES = [
  {
    id: 'welcome-sequence',
    title: 'Welcome Sequence (Days 1-3)',
    steps: ['Deliver free kit', 'Story + social proof', 'Core offer pitch']
  },
  {
    id: 'cart-recovery',
    title: 'Cart Recovery (Hours 1-24)',
    steps: ['Reminder', 'FAQ objection handling', 'Urgency close']
  },
  {
    id: 'buyer-ascension',
    title: 'Buyer Ascension (Week 1)',
    steps: ['Thank you + access', 'Upsell bundle', 'Subscription invitation']
  }
];

const SEO_WORKFLOWS = [
  'How to start selling digital products in [NICHE] with zero inventory',
  'Best [NICHE] digital templates that save hours every week',
  'Beginner guide to pricing [NICHE] digital downloads for profit',
  '[NICHE] digital product ideas that people buy every day',
  'How creators scale [NICHE] product sales with PayPal automation'
];

const AD_CHANNELS = ['Instagram Reels', 'TikTok', 'YouTube Shorts', 'Pinterest', 'Facebook Groups'];
const SOCIAL_PUSH_PLATFORMS = ['Facebook', 'Instagram', 'TikTok', 'YouTube', 'Pinterest', 'X', 'LinkedIn'];
const COUPON_CODES = {
  SAVE10: 10,
  SAVE15: 15,
  FLASH20: 20
};

const NICHE_VISUALS = {
  Fitness: { emoji: '🔥', angle: 'Before/After Motivation Creative' },
  Marketing: { emoji: '🚀', angle: 'Growth Result Snapshot Creative' },
  Business: { emoji: '📈', angle: 'Daily Visibility Boost Creative' },
  Productivity: { emoji: '✅', angle: 'Transformation Checklist Creative' },
  Career: { emoji: '💼', angle: 'Professional Upgrade Creative' },
  Finance: { emoji: '💰', angle: 'Money Control Dashboard Creative' },
  Design: { emoji: '🎨', angle: 'Scroll-Stopping Visual Creative' },
  Audio: { emoji: '🎧', angle: 'Immersive Sound Preview Creative' }
};

const NICHE_LIVE_AD_DETAILS = {
  Fitness: {
    buyerType: 'Health-focused buyers who want practical day-to-day structure',
    promise: 'Simple fitness and nutrition guidance built for consistent progress.',
    proofPoint: 'Uses structured routines and daily tracking language that improves clarity.',
    includes: ['Clear routine structure', 'Daily checklist style execution', 'Beginner-friendly flow']
  },
  Marketing: {
    buyerType: 'Creators and small brands trying to grow attention quickly',
    promise: 'Faster content ideation and more consistent publishing output.',
    proofPoint: 'Copy focuses on speed, practical outcomes, and audience engagement.',
    includes: ['Hook-first messaging', 'Short-form platform framing', 'Conversion-focused CTA']
  },
  Business: {
    buyerType: 'Founders and side-hustlers building repeatable offer systems',
    promise: 'Easier execution with templates designed for daily visibility.',
    proofPoint: 'Highlights time savings, revenue clarity, and practical implementation.',
    includes: ['Offer clarity', 'Daily publishing support', 'Revenue-oriented positioning']
  },
  Productivity: {
    buyerType: 'Professionals and students who want better planning discipline',
    promise: 'Less overwhelm through practical workflows that are easy to maintain.',
    proofPoint: 'Emphasizes simple setup, daily consistency, and measurable outputs.',
    includes: ['Focus framework', 'Habit-support language', 'Step-by-step structure']
  },
  Career: {
    buyerType: 'Job seekers and professionals improving interview confidence',
    promise: 'Clear communication and stronger positioning in applications.',
    proofPoint: 'Uses confidence-first copy with immediate practical use cases.',
    includes: ['Interview-ready prompts', 'Professional positioning', 'Actionable templates']
  },
  Finance: {
    buyerType: 'Budget-conscious buyers who need better cashflow control',
    promise: 'Simple money systems that support daily financial clarity.',
    proofPoint: 'Trust-forward copy avoids hype and focuses on practical planning.',
    includes: ['Budget structure', 'Debt visibility', 'Weekly control habits']
  },
  Design: {
    buyerType: 'Content creators needing visuals that earn more clicks',
    promise: 'Higher visual impact without spending hours designing from scratch.',
    proofPoint: 'Creative framing focuses on CTR improvement and publish speed.',
    includes: ['Scroll-stopping style', 'Creator-ready assets', 'Quick launch format']
  },
  Audio: {
    buyerType: 'Podcasters and editors who need polished sound fast',
    promise: 'Improved production feel with reusable ready-made audio assets.',
    proofPoint: 'Messaging reinforces quality, consistency, and immediate usability.',
    includes: ['Ready-to-use audio pieces', 'Cleaner brand sound', 'Workflow speed gains']
  },
  General: {
    buyerType: 'Digital buyers searching for practical results quickly',
    promise: 'Actionable assets with direct utility and fast implementation.',
    proofPoint: 'Benefit-first copy with straightforward value framing.',
    includes: ['Practical outcomes', 'Simple onboarding', 'Immediate use']
  }
};

const GLOBAL_MARKETS = {
  US: { label: 'United States', currency: 'USD', multiplier: 1, language: 'English' },
  GB: { label: 'United Kingdom', currency: 'GBP', multiplier: 0.79, language: 'English' },
  EU: { label: 'Euro Area', currency: 'EUR', multiplier: 0.92, language: 'English' },
  CA: { label: 'Canada', currency: 'CAD', multiplier: 1.36, language: 'English/French' },
  AU: { label: 'Australia', currency: 'AUD', multiplier: 1.52, language: 'English' },
  IN: { label: 'India', currency: 'INR', multiplier: 83.4, language: 'English/Hindi' },
  BR: { label: 'Brazil', currency: 'BRL', multiplier: 5.4, language: 'Portuguese' },
  NG: { label: 'Nigeria', currency: 'NGN', multiplier: 1535, language: 'English' }
};

const AI_AUDIENCE_BLUEPRINTS = {
  Fitness: {
    audience: 'Busy adults focused on body composition, energy, and daily wellness',
    approach:
      'Lead with practical routines, meal structure, and measurable progress. Use supportive language and clear outcomes.'
  },
  Marketing: {
    audience: 'Creators, coaches, and small businesses needing faster growth content',
    approach: 'Use speed-to-result messaging with examples and strong calls to action.'
  },
  Business: {
    audience: 'Founders and side-hustle sellers trying to increase visibility and conversions',
    approach: 'Focus on revenue lift, time savings, and repeatable systems.'
  },
  Productivity: {
    audience: 'Professionals and students who want structure, consistency, and execution',
    approach: 'Position as daily workflow upgrade with simple setup and fast wins.'
  },
  Career: {
    audience: 'Job seekers and professionals preparing for interviews and promotions',
    approach: 'Emphasize confidence, better positioning, and immediate application.'
  },
  Finance: {
    audience: 'People improving cash flow, budgeting, and debt control',
    approach: 'Use trust-oriented language, clarity, and practical implementation.'
  },
  Design: {
    audience: 'Content creators and marketers needing visuals that improve click-through rates',
    approach: 'Lead with visual outcomes, speed, and conversion-focused examples.'
  },
  Audio: {
    audience: 'Podcasters, editors, and creators wanting polished sound quickly',
    approach: 'Highlight production quality and immediate usability.'
  },
  General: {
    audience: 'Digital buyers looking for clear utility and fast outcomes',
    approach: 'Use benefit-first copy and strong before/after framing.'
  }
};

const MARKET_AD_TONES = {
  US: 'instant access and fast practical wins',
  GB: 'reliable value and straightforward outcomes',
  EU: 'clear transformation and practical implementation',
  CA: 'friendly practical guidance and confidence',
  AU: 'action-first, simple, and results-driven',
  IN: 'high value, affordability, and immediate utility',
  BR: 'energetic transformation with social proof momentum',
  NG: 'high-utility offers with quick implementation and value'
};

const PERSUASIVE_WORDS = [
  'proven',
  'instant',
  'limited-time',
  'transform',
  'results',
  'save',
  'practical',
  'fast',
  'exclusive',
  'high-value'
];

const AI_DEMAND_SIGNALS = {
  Marketing: {
    trend: 'Short-form growth systems and plug-and-play hooks are surging globally.',
    score: 95
  },
  Business: {
    trend: 'Small businesses are buying ready-made template bundles to ship faster.',
    score: 92
  },
  Productivity: {
    trend: 'Daily planning, focus workflows, and habit operating systems remain in high demand.',
    score: 90
  },
  Career: {
    trend: 'Interview prep and modern resume kits keep performing in multiple regions.',
    score: 88
  },
  Finance: {
    trend: 'Budgeting, debt payoff, and cashflow planners are consistently purchased.',
    score: 89
  },
  Fitness: {
    trend: 'At-home fitness protocols and meal planning systems continue to convert well.',
    score: 91
  },
  Design: {
    trend: 'Done-for-you design assets are strong for creators and agencies.',
    score: 86
  },
  Audio: {
    trend: 'Podcast and video audio packs are growing with creator demand.',
    score: 82
  },
  General: {
    trend: 'Actionable, outcomes-driven digital kits remain evergreen.',
    score: 84
  }
};

const AI_PRODUCT_IDEA_LIBRARY = {
  Marketing: {
    name: '30-Day Viral Content Sprint Planner',
    format: 'PDF + Notion',
    price: 14,
    description: 'Step-by-step daily content execution planner with prompts, hooks, and KPI tracker.',
    dailyNeed: 'Creators need a daily system to plan and publish high-performing content quickly.'
  },
  Business: {
    name: 'Instant Offer Stack Builder Kit',
    format: 'Canva + DOCX',
    price: 15,
    description: 'Offer creation templates, pricing sheets, and launch checklists for fast sales pages.',
    dailyNeed: 'Small business owners need practical templates to launch profitable offers faster.'
  },
  Productivity: {
    name: 'Deep Work Command Center Templates',
    format: 'Notion + PDF',
    price: 13,
    description: 'Focus framework, weekly sprint dashboards, and habit systems for high output.',
    dailyNeed: 'Buyers need practical planning systems to improve consistency and execution.'
  },
  Career: {
    name: 'Interview Win Playbook + Answer Bank',
    format: 'PDF + DOCX',
    price: 12,
    description: 'Interview scripts, STAR response templates, and compensation prep worksheets.',
    dailyNeed: 'Job seekers need clear interview structure and confident response frameworks.'
  },
  Finance: {
    name: 'Paycheck-to-Profit Budget OS',
    format: 'Google Sheets + PDF',
    price: 12,
    description: 'Budgeting dashboards, debt payoff planner, and weekly money check-in workflow.',
    dailyNeed: 'People need practical money systems to improve savings and control spending.'
  },
  Fitness: {
    name: 'Healthy Pregnancy Meal Plan System',
    format: 'PDF + Meal Planner',
    price: 16,
    description: 'Balanced weekly meal planning templates for expecting mothers focused on consistent nutrition.',
    dailyNeed: 'Pregnant women need easy, structured meal planning support for daily nutrition routines.'
  },
  Design: {
    name: 'High-CTR Creator Visual Pack',
    format: 'Canva + PNG',
    price: 11,
    description: 'Scroll-stopping headline layouts, thumbnail frameworks, and CTA graphic elements.',
    dailyNeed: 'Creators need conversion-oriented visuals for daily publishing and promotions.'
  },
  Audio: {
    name: 'Podcast Growth Audio Toolkit',
    format: 'WAV + MP3',
    price: 10,
    description: 'Intro/outro stingers, transitions, and sound branding assets for creators.',
    dailyNeed: 'Podcasters need reusable audio assets to publish polished episodes consistently.'
  },
  General: {
    name: 'Digital Product Launch Accelerator',
    format: 'PDF + Checklist',
    price: 14,
    description: 'Launch blueprint with offer planning, pricing, and promotion scripts.',
    dailyNeed: 'New sellers need a practical launch roadmap to start monetizing quickly.'
  }
};

const buildAdHeadline = (item, variant, livePrice) => {
  if (variant === 'B') {
    return `Only today: ${item.name} at ${fmtMoney(livePrice)}. Instant access, practical results, limited-time sale.`;
  }

  return `Transform faster with ${item.name}. Get a simple proven path and start now for only ${fmtMoney(livePrice)}.`;
};

const getNicheLiveAdDetails = (item) => {
  const details = NICHE_LIVE_AD_DETAILS[item.niche] || NICHE_LIVE_AD_DETAILS.General;
  return {
    ...details,
    includes: Array.isArray(details.includes) ? details.includes.slice(0, 3) : []
  };
};

const createPayPalCheckoutUrl = (item, amount) => {
  const safeAmount = Number(amount) > 0 ? Number(amount) : item.suggestedPrice;
  const urlParams = typeof window === 'undefined' ? new URLSearchParams() : new URLSearchParams(window.location.search);
  const refCode = urlParams.get('ref') || '';
  const customValue = refCode ? `${item.id}|${safeAmount.toFixed(2)}|ref=${refCode}` : `${item.id}|${safeAmount.toFixed(2)}`;

  const params = new URLSearchParams({
    cmd: '_xclick',
    business: PAYPAL_BUSINESS_EMAIL,
    item_name: item.name,
    item_number: item.id,
    amount: safeAmount.toFixed(2),
    currency_code: PAYPAL_CURRENCY,
    notify_url: `${API_BASE_URL}/api/paypal/ipn`,
    return: `${WEB_BASE_URL}/?payment=success&product=${item.id}`,
    cancel_return: `${WEB_BASE_URL}/?payment=cancelled&product=${item.id}`,
    custom: customValue,
    no_shipping: '1'
  });

  return `https://www.paypal.com/cgi-bin/webscr?${params.toString()}`;
};

const createPayPalSubscriptionUrl = ({ planName, monthlyPrice }) => {
  const params = new URLSearchParams({
    cmd: '_xclick-subscriptions',
    business: PAYPAL_BUSINESS_EMAIL,
    item_name: planName,
    currency_code: PAYPAL_CURRENCY,
    a3: Number(monthlyPrice).toFixed(2),
    p3: '1',
    t3: 'M',
    src: '1',
    no_shipping: '1'
  });

  return `https://www.paypal.com/cgi-bin/webscr?${params.toString()}`;
};

function App() {
  const [customProducts, setCustomProducts] = useState([]);
  const [newProduct, setNewProduct] = useState({
    name: '',
    niche: 'General',
    format: 'PDF',
    suggestedPrice: 9,
    description: '',
    dailyNeed: 'Helps buyers solve a practical day-to-day problem quickly.',
    source: 'https://www.idplr.com/',
    deliveryAsset: 'https://example.com/downloads/new-product.zip'
  });
  const [editingProduct, setEditingProduct] = useState(null);
  const [deleteConfirm, setDeleteConfirm] = useState(null);
  const [isAdminAuthenticated, setIsAdminAuthenticated] = useState(false);
  const [adminUsernameInput, setAdminUsernameInput] = useState('');
  const [adminPasswordInput, setAdminPasswordInput] = useState('');
  const [adminAuthError, setAdminAuthError] = useState('');
  const [query, setQuery] = useState('');
  const [niche, setNiche] = useState('All');
  const [storeName, setStoreName] = useState('Brandglowdigital.com');
  const [tagline, setTagline] = useState('Instant-download digital products priced to convert with AI-assisted selling tools built in.');
  const [selectedProducts, setSelectedProducts] = useState(
    FREE_RESELL_PRODUCTS.map((item) => ({ ...item, listingPrice: item.suggestedPrice }))
  );
  const [adminToken, setAdminToken] = useState(import.meta.env.VITE_ADMIN_TOKEN || '');
  const [metrics, setMetrics] = useState(null);
  const [metricsError, setMetricsError] = useState('');
  const [isLoadingMetrics, setIsLoadingMetrics] = useState(false);
  const [platformApiKey, setPlatformApiKey] = useState(import.meta.env.VITE_PLATFORM_API_KEY || '');
  const [platformName, setPlatformName] = useState('shopify');
  const [platformItemName, setPlatformItemName] = useState('Starter Digital Bundle');
  const [platformItemId, setPlatformItemId] = useState('starter-bundle-001');
  const [platformAmount, setPlatformAmount] = useState(9);
  const [platformPaymentLink, setPlatformPaymentLink] = useState('');
  const [platformError, setPlatformError] = useState('');
  const [openProduct, setOpenProduct] = useState(null);
  const [activeFaq, setActiveFaq] = useState(FAQS[0].id);
  const [leadEmail, setLeadEmail] = useState('');
  const [leadStatus, setLeadStatus] = useState('');
  const [offerDeadline, setOfferDeadline] = useState(null);
  const [offerCountdown, setOfferCountdown] = useState('');
  const [offerExpired, setOfferExpired] = useState(false);
  const [funnelStats, setFunnelStats] = useState(defaultFunnel);
  const [leadCount, setLeadCount] = useState(0);
  const [goalMonthlyRevenue, setGoalMonthlyRevenue] = useState(10000);
  const [goalAnnualRevenue, setGoalAnnualRevenue] = useState(120000);
  const [affiliateCode, setAffiliateCode] = useState('PARTNER01');
  const [activeRefCode, setActiveRefCode] = useState('');
  const [affiliateClickSummary, setAffiliateClickSummary] = useState([]);
  const [recentLeads, setRecentLeads] = useState([]);
  const [seoNiche, setSeoNiche] = useState('marketing');
  const [growthMessage, setGrowthMessage] = useState('');
  const [sequenceId, setSequenceId] = useState('welcome-sequence');
  const [sequenceRecipient, setSequenceRecipient] = useState('');
  const [sequenceFirstName, setSequenceFirstName] = useState('');
  const [sequenceStatus, setSequenceStatus] = useState('');
  const [couponInput, setCouponInput] = useState('SAVE10');
  const [activeDiscountPercent, setActiveDiscountPercent] = useState(10);
  const [couponStatus, setCouponStatus] = useState('SAVE10 applied. You unlocked 10% off all products.');
  const [adVariant, setAdVariant] = useState('A');
  const [carouselIndex, setCarouselIndex] = useState(0);
  const [productTests, setProductTests] = useState({});
  const [testMetrics, setTestMetrics] = useState({});
  const [activeTestVariants, setActiveTestVariants] = useState({});
  const [passiveIncomeMetrics, setPassiveIncomeMetrics] = useState({
    totalRevenue: 0,
    salesCount: 0,
    revenueByProduct: {},
    revenueByDay: {},
    revenueByHour: {},
    lastSaleTime: null,
    lastSaleAmount: null,
    lastSaleProduct: null
  });
  const [notificationEmail, setNotificationEmail] = useState('ajones60166@gmail.com');
  const [emailNotifications, setEmailNotifications] = useState(true);
  const [notificationPhone, setNotificationPhone] = useState('18764327723');
  const [smsNotifications, setSmsNotifications] = useState(true);
  const [salesHistory, setSalesHistory] = useState([]);
  const [revenueProjections, setRevenueProjections] = useState({
    dailyAverage: 0,
    weeklyProjection: 0,
    monthlyProjection: 0,
    annualProjection: 0
  });
  const [topSellingProducts, setTopSellingProducts] = useState([]);
  const [notificationsSent, setNotificationsSent] = useState(0);
  const [notificationErrors, setNotificationErrors] = useState([]);
  const [autoAdsByProduct, setAutoAdsByProduct] = useState({});
  const [adAutomationLog, setAdAutomationLog] = useState([]);
  const [autopilotEnabled, setAutopilotEnabled] = useState(true);
  const [globalMarket, setGlobalMarket] = useState('US');
  const [globalAutopilotNote, setGlobalAutopilotNote] = useState('Autopilot is active and optimizing for global demand.');
  const [aiWorkerEnabled, setAiWorkerEnabled] = useState(true);
  const [aiWorkerSummary, setAiWorkerSummary] = useState('AI worker is monitoring store operations.');
  const [aiWorkerHealthScore, setAiWorkerHealthScore] = useState(0);
  const [aiWorkerAlerts, setAiWorkerAlerts] = useState([]);
  const [aiAudiencePlans, setAiAudiencePlans] = useState([]);
  const [aiExecutionActions, setAiExecutionActions] = useState([]);
  const [aiReportStatus, setAiReportStatus] = useState('');
  const [aiDemandInsights, setAiDemandInsights] = useState([]);
  const [aiCreatedStatus, setAiCreatedStatus] = useState('');
  const [adPushStatus, setAdPushStatus] = useState('');
  const [adPushResults, setAdPushResults] = useState([]);
  const [pricingOverrides, setPricingOverrides] = useState({});
  const [pricingStatus, setPricingStatus] = useState('');
  const [pricingSuggestions, setPricingSuggestions] = useState([]);
  const [isLoadingPricingSuggestions, setIsLoadingPricingSuggestions] = useState(false);
  const [publicAnalyticsSummary, setPublicAnalyticsSummary] = useState(null);

  const allProducts = useMemo(
    () => applyPriceOverrides([...FREE_RESELL_PRODUCTS, ...customProducts], pricingOverrides),
    [customProducts, pricingOverrides]
  );
  const uniqueNiches = ['All', ...new Set(allProducts.map((item) => item.niche))];

  // Track test performance
  const trackTestMetric = (productId, metricType) => {
    setTestMetrics((prev) => {
      const key = `${productId}-${activeTestVariants[productId] || 'A'}`;
      return {
        ...prev,
        [key]: {
          ...prev[key],
          impressions: (prev[key]?.impressions || 0) + (metricType === 'impression' ? 1 : 0),
          clicks: (prev[key]?.clicks || 0) + (metricType === 'click' ? 1 : 0),
          conversions: (prev[key]?.conversions || 0) + (metricType === 'conversion' ? 1 : 0)
        }
      };
    });
  };

  // Create product variation
  const createProductVariant = (productId, variantName, changes) => {
    setProductTests((prev) => ({
      ...prev,
      [productId]: {
        ...prev[productId],
        [variantName]: changes
      }
    }));
  };

  // Get active product version
  const getProductVariant = (product) => {
    const variant = activeTestVariants[product.id];
    if (!variant || !productTests[product.id]?.[variant]) {
      return product;
    }
    return { ...product, ...productTests[product.id][variant] };
  };

  // Get test winner
  const getTestWinner = (productId) => {
    const variants = Object.keys(productTests[productId] || {});
    if (variants.length === 0) return null;

    let winner = variants[0];
    let bestScore = 0;

    variants.forEach((variant) => {
      const metrics = testMetrics[`${productId}-${variant}`] || { impressions: 0, clicks: 0, conversions: 0 };
      const score = metrics.conversions || 0;
      if (score > bestScore) {
        bestScore = score;
        winner = variant;
      }
    });

    return winner;
  };

  // Get test stats
  const getTestStats = (productId) => {
    const variants = Object.keys(productTests[productId] || {});
    if (variants.length === 0) return null;

    const stats = {};
    variants.forEach((variant) => {
      const key = `${productId}-${variant}`;
      const metrics = testMetrics[key] || { impressions: 0, clicks: 0, conversions: 0 };
      const ctr = metrics.impressions > 0 ? ((metrics.clicks / metrics.impressions) * 100).toFixed(1) : 0;
      const cvr = metrics.clicks > 0 ? ((metrics.conversions / metrics.clicks) * 100).toFixed(1) : 0;
      stats[variant] = { ...metrics, ctr, cvr };
    });

    return stats;
  };

  // Record a sale for passive income tracking
  const recordSale = (productId, amount) => {
    const now = new Date();
    const dateKey = now.toISOString().split('T')[0];
    const hourKey = now.getHours();
    const dayKey = now.toLocaleDateString('en-US', { weekday: 'long' });

    const saleRecord = {
      id: `sale-${Date.now()}`,
      productId,
      amount,
      timestamp: now.toISOString(),
      dateKey,
      hourKey,
      dayKey
    };

    const product = allProducts.find((p) => p.id === productId);
    const productName = product?.name || 'Unknown Product';

    setPassiveIncomeMetrics((prev) => {
      const newMetrics = { ...prev };
      newMetrics.totalRevenue = Number((newMetrics.totalRevenue + amount).toFixed(2));
      newMetrics.salesCount = newMetrics.salesCount + 1;
      newMetrics.lastSaleTime = now.toLocaleTimeString();
      newMetrics.lastSaleAmount = amount;
      newMetrics.lastSaleProduct = productName;

      newMetrics.revenueByProduct[productId] = (newMetrics.revenueByProduct[productId] || 0) + amount;
      newMetrics.revenueByDay[dateKey] = (newMetrics.revenueByDay[dateKey] || 0) + amount;
      newMetrics.revenueByHour[hourKey] = (newMetrics.revenueByHour[hourKey] || 0) + amount;

      return newMetrics;
    });

    setSalesHistory((prev) => [saleRecord, ...prev]);

    // Send email notification
    if (emailNotifications && notificationEmail) {
      sendEmailNotification(productName, amount, notificationEmail);
    }

    // Send SMS notification
    if (smsNotifications && notificationPhone) {
      sendSmsNotification(productName, amount, notificationPhone);
    }
  };

  // Send email notification
  const sendEmailNotification = async (productName, amount, email) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/notifications/email`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          to: email,
          subject: `💰 New Sale! ${productName} sold for ${fmtMoney(amount)}`,
          productName,
          amount: fmtMoney(amount),
          timestamp: new Date().toLocaleString(),
          storeName: storeName
        })
      });

      if (response.ok) {
        setNotificationsSent((prev) => prev + 1);
        console.log(`✅ Email sent to ${email}: ${productName} sold for ${fmtMoney(amount)}`);
      } else {
        const error = `Email failed: ${response.statusText}`;
        setNotificationErrors((prev) => [...prev, error]);
        console.error(error);
      }
    } catch (err) {
      const error = `Email error: ${err.message}`;
      setNotificationErrors((prev) => [...prev, error]);
      console.error(error);
    }
  };

  // Send SMS notification
  const sendSmsNotification = async (productName, amount, phone) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/notifications/sms`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          to: phone,
          productName,
          amount: fmtMoney(amount),
          timestamp: new Date().toLocaleString(),
          storeName: storeName
        })
      });

      if (response.ok) {
        setNotificationsSent((prev) => prev + 1);
        console.log(`✅ SMS sent to ${phone}: ${productName} sold for ${fmtMoney(amount)}`);
      } else {
        const error = `SMS failed: ${response.statusText}`;
        setNotificationErrors((prev) => [...prev, error]);
        console.error(error);
      }
    } catch (err) {
      const error = `SMS error: ${err.message}`;
      setNotificationErrors((prev) => [...prev, error]);
      console.error(error);
    }
  };

  // Calculate revenue projections
  const calculateProjections = () => {
    const revenueValues = Object.values(passiveIncomeMetrics.revenueByDay);
    if (revenueValues.length === 0) {
      return { dailyAverage: 0, weeklyProjection: 0, monthlyProjection: 0, annualProjection: 0 };
    }

    const dailyAverage = revenueValues.reduce((sum, val) => sum + val, 0) / revenueValues.length;
    const weeklyProjection = dailyAverage * 7;
    const monthlyProjection = dailyAverage * 30;
    const annualProjection = dailyAverage * 365;

    return {
      dailyAverage: Number(dailyAverage.toFixed(2)),
      weeklyProjection: Number(weeklyProjection.toFixed(2)),
      monthlyProjection: Number(monthlyProjection.toFixed(2)),
      annualProjection: Number(annualProjection.toFixed(2))
    };
  };

  // Get top selling products
  const getTopSellingProducts = () => {
    return Object.entries(passiveIncomeMetrics.revenueByProduct)
      .map(([productId, revenue]) => {
        const product = allProducts.find((p) => p.id === productId);
        const saleCount = salesHistory.filter((s) => s.productId === productId).length;
        return {
          product: product?.name || 'Unknown',
          productId,
          revenue: Number(revenue.toFixed(2)),
          saleCount,
          avgPrice: saleCount > 0 ? Number((revenue / saleCount).toFixed(2)) : 0
        };
      })
      .sort((a, b) => b.revenue - a.revenue)
      .slice(0, 5);
  };

  // Get peak hours
  const getPeakHours = () => {
    return Object.entries(passiveIncomeMetrics.revenueByHour)
      .map(([hour, revenue]) => ({ hour: `${String(hour).padStart(2, '0')}:00`, revenue: Number(revenue.toFixed(2)) }))
      .sort((a, b) => b.revenue - a.revenue)
      .slice(0, 3);
  };

  const activeMarket = GLOBAL_MARKETS[globalMarket] || GLOBAL_MARKETS.US;

  const fmtMarketMoney = (value) => {
    try {
      return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: activeMarket.currency,
        maximumFractionDigits: 2
      }).format(Number(value || 0));
    } catch {
      return fmtMoney(value);
    }
  };

  const getLocalizedPrice = (priceUsd) => Number((Number(priceUsd || 0) * activeMarket.multiplier).toFixed(2));

  const getAutomationDemandScore = (product) => {
    const base = getDemandScore(product.demand);
    const salesCount = salesHistory.filter((item) => item.productId === product.id).length;
    const variantConversionLift = Object.entries(testMetrics)
      .filter(([key]) => key.startsWith(`${product.id}-`))
      .reduce((sum, [, metrics]) => sum + (metrics.conversions || 0), 0);

    return Math.min(100, base + salesCount * 3 + variantConversionLift * 2);
  };

  // Test/demo: Add sample sale
  const addSampleSale = () => {
    const randomProduct = allProducts[Math.floor(Math.random() * allProducts.length)];
    const randomPrice = getDiscountedPrice(randomProduct.suggestedPrice);
    recordSale(randomProduct.id, randomPrice);
  };

  const getDiscountedPrice = (price) => {
    const base = Number(price) || 0;
    const discounted = base * (1 - activeDiscountPercent / 100);
    return Number(Math.max(1, discounted).toFixed(2));
  };

  const applyCoupon = () => {
    const normalized = couponInput.trim().toUpperCase();
    const discount = COUPON_CODES[normalized];

    if (!discount) {
      setActiveDiscountPercent(0);
      setCouponStatus('Invalid code. Try SAVE10, SAVE15, or FLASH20.');
      return;
    }

    setActiveDiscountPercent(discount);
    setCouponStatus(`${normalized} applied. You unlocked ${discount}% off all products.`);
  };

  const buildAdCaptions = (item) => ({
    'Instagram Reels': `Stop scrolling. If you want faster results this week, ${item.name} gives you the exact shortcut for just ${fmtMoney(getDiscountedPrice(item.suggestedPrice))}. Tap now.`,
    TikTok: `POV: You finally found the product that saves time and gets results. ${item.name} is only ${fmtMoney(getDiscountedPrice(item.suggestedPrice))}. Get instant access now.`,
    'YouTube Shorts': `Want the easy way? ${item.name} is built to deliver a quick win immediately. Today only ${fmtMoney(getDiscountedPrice(item.suggestedPrice))}. Click before this sale ends.`,
    Pinterest: `Save this now: ${item.name} is a high-value digital product at ${fmtMoney(getDiscountedPrice(item.suggestedPrice))}. Pin it, then purchase before the price goes back up.`,
    'Facebook Groups': `Members asked for practical results. ${item.name} is now ${fmtMoney(getDiscountedPrice(item.suggestedPrice))} with instant download. Claim it while this discount is active.`
  });

  const scoreAdCopyQuality = (bundle) => {
    const lines = [
      bundle.headlineA,
      bundle.headlineB,
      ...Object.values(bundle.primaryCaptions || {}),
      ...Object.values(bundle.secondaryCaptions || {})
    ]
      .join(' ')
      .toLowerCase();

    const persuasiveHits = PERSUASIVE_WORDS.filter((word) => lines.includes(word)).length;
    const channelCoverage = Object.keys(bundle.primaryCaptions || {}).length;
    const quality = Math.min(100, 55 + persuasiveHits * 4 + channelCoverage * 3);
    return quality;
  };

  const generateAutomatedAdBundle = (product) => {
    const livePrice = getDiscountedPrice(product.suggestedPrice);
    const urgency = `Limited-time offer: ${fmtMoney(livePrice)} in ${activeMarket.label}.`;
    const strategy = getAiAudienceStrategy(product);
    const tone = MARKET_AD_TONES[globalMarket] || MARKET_AD_TONES.US;

    const primaryCaptions = {
      'Instagram Reels': `Stop scrolling. ${product.name} helps ${strategy.audience.toLowerCase()} with ${tone}. ${urgency}`,
      TikTok: `POV: You found ${product.name} and got a proven shortcut with immediate practical steps. ${urgency}`,
      'YouTube Shorts': `Want practical results without guesswork? ${product.name} gives a proven roadmap. ${urgency}`,
      Pinterest: `Save this now: ${product.name} is a high-value solution for ${strategy.audience.toLowerCase()}. ${urgency}`,
      'Facebook Groups': `Community pick: ${product.name} delivers practical outcomes fast for ${strategy.audience.toLowerCase()}. ${urgency}`
    };

    const secondaryCaptions = {
      'Instagram Reels': `Daily problem solved: ${product.dailyNeed} Start with ${product.name} today.`,
      TikTok: `No fluff. ${product.name} is structured for quick wins and consistent execution.`,
      'YouTube Shorts': `${product.name} is built for buyers who want practical outcomes and momentum.`,
      Pinterest: `High-conversion digital offer: ${product.name} with instant access and clear value.`,
      'Facebook Groups': `Practical, proven, and actionable: ${product.name} is ready for immediate use.`
    };

    const bundle = {
      productId: product.id,
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
      market: activeMarket.label,
      audienceSegment: strategy.audience,
      approach: strategy.approach,
      headlineA: `Proven path: ${product.name} helps you get results faster for only ${fmtMoney(livePrice)}.`,
      headlineB: `Exclusive ${activeMarket.label} offer: ${product.name} at ${fmtMoney(livePrice)}. Start instantly.`,
      visualBrief: `${(NICHE_VISUALS[product.niche] || { angle: 'High-Conversion Creative' }).angle} with social proof, transformation framing, and strong CTA`,
      primaryCaptions,
      secondaryCaptions,
      primaryCTA: `Get Instant Access (${fmtMoney(livePrice)})`
    };

    return {
      ...bundle,
      qualityScore: scoreAdCopyQuality(bundle)
    };
  };

  const createAutomatedAdsForProduct = (product, reason = 'created') => {
    const bundle = generateAutomatedAdBundle(product);
    setAutoAdsByProduct((prev) => ({
      ...prev,
      [product.id]: bundle
    }));
    setAdAutomationLog((prev) => [
      {
        id: `${product.id}-${Date.now()}`,
        productName: product.name,
        reason,
        timestamp: new Date().toISOString()
      },
      ...prev
    ].slice(0, 40));
  };

  const createProductFromAiIdea = (idea) => {
    const safeId = `${idea.name
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-+|-+$/g, '')}-${Date.now().toString().slice(-6)}`;

    const product = {
      id: safeId,
      name: idea.name,
      niche: idea.niche,
      format: idea.format,
      rights: 'PLR',
      sourceCost: '$0',
      demand: idea.demand,
      dailyNeed: idea.dailyNeed,
      suggestedPrice: idea.suggestedPrice,
      deliveryAsset: 'https://example.com/downloads/new-product.zip',
      source: 'https://www.idplr.com/',
      description: idea.description
    };

    setCustomProducts((prev) => [product, ...prev]);
    createAutomatedAdsForProduct(product, 'ai-created');
    setAiCreatedStatus(`AI created ${product.name} and added it to your store.`);
  };

  const buildAiDemandInsights = () => {
    const nicheSales = salesHistory.reduce((acc, sale) => {
      const product = allProducts.find((item) => item.id === sale.productId);
      const key = product?.niche || 'General';
      acc[key] = (acc[key] || 0) + sale.amount;
      return acc;
    }, {});

    const nicheList = Object.keys(AI_DEMAND_SIGNALS);
    const insights = nicheList.map((nicheKey) => {
      const signal = AI_DEMAND_SIGNALS[nicheKey] || AI_DEMAND_SIGNALS.General;
      const salesMomentum = nicheSales[nicheKey] || 0;
      const score = Math.min(100, Math.round(signal.score + Math.min(12, salesMomentum / 20)));
      const idea = AI_PRODUCT_IDEA_LIBRARY[nicheKey] || AI_PRODUCT_IDEA_LIBRARY.General;

      return {
        niche: nicheKey,
        demandScore: score,
        trend: signal.trend,
        recommendedProduct: {
          name: idea.name,
          niche: nicheKey,
          format: idea.format,
          suggestedPrice: idea.price,
          description: idea.description,
          dailyNeed: idea.dailyNeed,
          demand: score >= 92 ? 'Very High' : score >= 84 ? 'High' : 'Medium'
        }
      };
    });

    return insights.sort((a, b) => b.demandScore - a.demandScore).slice(0, 6);
  };

  const handleAdminLogin = async (event) => {
    event.preventDefault();

    const username = adminUsernameInput.trim();
    const token = adminPasswordInput.trim();

    if (username !== ADMIN_OWNER_USERNAME) {
      setAdminAuthError('Invalid admin username.');
      return;
    }

    if (!token) {
      setAdminAuthError('Enter your admin access key.');
      return;
    }

    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/auth/check`, {
        headers: {
          'x-admin-token': token
        }
      });

      if (!response.ok) {
        setAdminAuthError('Invalid admin access key.');
        return;
      }

      setIsAdminAuthenticated(true);
      setAdminToken(token);
      setAdminPasswordInput('');
      setAdminAuthError('');
      localStorage.setItem('brandglow-admin-token', token);
    } catch {
      setAdminAuthError('Could not reach the API. Check your API URL and try again.');
    }
  };

  const handleAdminLogout = () => {
    setIsAdminAuthenticated(false);
    setAdminPasswordInput('');
    setAdminAuthError('');
    setAdminToken('');
    localStorage.removeItem('brandglow-admin-token');
  };

  const pushAdsToPlatforms = async () => {
    if (!adminToken.trim()) {
      setAdPushStatus('Set your admin token to push ad campaigns.');
      return;
    }

    setAdPushStatus('Preparing AI ad distribution payload...');

    const campaigns = globalPriorityProducts.slice(0, 5).map((product) => {
      const livePrice = getDiscountedPrice(product.suggestedPrice);
      const adBundle = autoAdsByProduct[product.id];
      return {
        id: product.id,
        productName: product.name,
        targetAudience: getAiAudienceStrategy(product).audience,
        landingUrl: createPayPalCheckoutUrl(product, livePrice),
        primaryCopy: adBundle?.headlineA || buildAdHeadline(product, 'A', livePrice),
        platforms: SOCIAL_PUSH_PLATFORMS
      };
    });

    try {
      const response = await fetch(`${API_BASE_URL}/api/ads/push?token=${encodeURIComponent(adminToken.trim())}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          storeName,
          campaigns
        })
      });

      if (!response.ok) {
        const payload = await response.json();
        throw new Error(payload.error || 'Could not push ad campaigns.');
      }

      const payload = await response.json();
      setAdPushResults(payload.campaigns || []);
      setAdPushStatus(`AI ad distribution prepared for ${payload.campaigns?.length || 0} products across popular platforms.`);
    } catch (error) {
      setAdPushStatus(error.message);
    }
  };

  const getAiAudienceStrategy = (product) => {
    const text = `${product.name} ${product.description} ${product.dailyNeed}`.toLowerCase();
    const base = AI_AUDIENCE_BLUEPRINTS[product.niche] || AI_AUDIENCE_BLUEPRINTS.General;

    if (text.includes('pregnan') || text.includes('mother') || text.includes('prenatal')) {
      return {
        audience:
          'Pregnant women and mothers who want practical healthy meal planning support',
        approach:
          'Use supportive, safety-conscious messaging focused on nutrition planning, consistency, and wellbeing. Avoid medical claims and recommend professional guidance when needed.'
      };
    }

    return base;
  };

  const downloadCsv = (filename, rows) => {
    if (!rows.length) {
      setGrowthMessage(`No data available to export for ${filename}.`);
      return;
    }

    const headers = Object.keys(rows[0]);
    const lines = [headers.join(',')];

    rows.forEach((row) => {
      const line = headers
        .map((header) => {
          const value = String(row[header] ?? '').replaceAll('"', '""');
          return `"${value}"`;
        })
        .join(',');

      lines.push(line);
    });

    const blob = new Blob([`${lines.join('\n')}\n`], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    link.click();
    URL.revokeObjectURL(url);
  };

  const trackFunnelEvent = async (eventType) => {
    try {
      await fetch(`${API_BASE_URL}/api/funnel/event`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ eventType })
      });
    } catch {
      // Ignore non-critical funnel tracking failures.
    }
  };

  const trackAnalyticsEvent = async (eventType, details = {}) => {
    if (typeof window !== 'undefined' && window.gtag) {
      window.gtag('event', eventType, details);
    }

    if (typeof window !== 'undefined' && window.fbq) {
      window.fbq('trackCustom', eventType, details);
    }

    try {
      await fetch(`${API_BASE_URL}/api/analytics/event`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          eventType,
          page: typeof window !== 'undefined' ? window.location.pathname : '/',
          ...details
        })
      });
    } catch {
      // Ignore non-critical analytics tracking failures.
    }
  };

  useEffect(() => {
    trackFunnelEvent('visit');
    trackAnalyticsEvent('page_view', { context: 'homepage' });
  }, []);

  useEffect(() => {
    if (typeof window === 'undefined') {
      return;
    }

    if (GA_MEASUREMENT_ID && !window.gtag) {
      const script = document.createElement('script');
      script.async = true;
      script.src = `https://www.googletagmanager.com/gtag/js?id=${GA_MEASUREMENT_ID}`;
      document.head.appendChild(script);

      window.dataLayer = window.dataLayer || [];
      window.gtag = function gtag() {
        window.dataLayer.push(arguments);
      };
      window.gtag('js', new Date());
      window.gtag('config', GA_MEASUREMENT_ID);
    }

    if (META_PIXEL_ID && !window.fbq) {
      const pixelScript = document.createElement('script');
      pixelScript.text = `!function(f,b,e,v,n,t,s){if(f.fbq)return;n=f.fbq=function(){n.callMethod?` +
        `n.callMethod.apply(n,arguments):n.queue.push(arguments)};if(!f._fbq)f._fbq=n;` +
        `n.push=n;n.loaded=!0;n.version='2.0';n.queue=[];t=b.createElement(e);t.async=!0;` +
        `t.src=v;s=b.getElementsByTagName(e)[0];s.parentNode.insertBefore(t,s)}(window, document,'script',` +
        `'https://connect.facebook.net/en_US/fbevents.js');fbq('init', '${META_PIXEL_ID}');fbq('track', 'PageView');`;
      document.head.appendChild(pixelScript);
    }
  }, []);

  useEffect(() => {
    const loadPublicAnalyticsSummary = async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/api/analytics/summary`);
        if (!response.ok) {
          return;
        }

        const payload = await response.json();
        setPublicAnalyticsSummary(payload);
      } catch {
        // Ignore analytics summary failures.
      }
    };

    loadPublicAnalyticsSummary();
  }, []);

  useEffect(() => {
    const loadLivePricing = async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/api/pricing`);
        if (!response.ok) {
          return;
        }

        const payload = await response.json();
        if (payload?.prices && typeof payload.prices === 'object') {
          setPricingOverrides(payload.prices);
        }
      } catch {
        // Ignore pricing fetch failures and continue using local defaults.
      }
    };

    loadLivePricing();
  }, []);

  useEffect(() => {
    const savedToken = localStorage.getItem('brandglow-admin-token');
    if (savedToken) {
      setAdminToken(savedToken);
    }
  }, []);

  useEffect(() => {
    try {
      const raw = localStorage.getItem('custom-digital-products');
      if (!raw) {
        return;
      }

      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed)) {
        setCustomProducts(parsed);
      }
    } catch {
      // Ignore malformed local storage values.
    }
  }, []);

  useEffect(() => {
    localStorage.setItem('custom-digital-products', JSON.stringify(customProducts));
  }, [customProducts]);

  useEffect(() => {
    try {
      const raw = localStorage.getItem('automated-ads-by-product');
      if (!raw) {
        return;
      }

      const parsed = JSON.parse(raw);
      if (parsed && typeof parsed === 'object') {
        setAutoAdsByProduct(parsed);
      }
    } catch {
      // Ignore malformed local storage values.
    }
  }, []);

  useEffect(() => {
    localStorage.setItem('automated-ads-by-product', JSON.stringify(autoAdsByProduct));
  }, [autoAdsByProduct]);

  useEffect(() => {
    if (!allProducts.length) {
      return;
    }

    setAutoAdsByProduct((prev) => {
      const next = { ...prev };
      let changed = false;

      allProducts.forEach((product) => {
        if (!next[product.id]) {
          next[product.id] = generateAutomatedAdBundle(product);
          changed = true;
        }
      });

      Object.keys(next).forEach((productId) => {
        if (!allProducts.some((product) => product.id === productId)) {
          delete next[productId];
          changed = true;
        }
      });

      return changed ? next : prev;
    });
  }, [allProducts]);

  useEffect(() => {
    const insights = buildAiDemandInsights();
    setAiDemandInsights(insights);
  }, [salesHistory, globalMarket, customProducts]);

  useEffect(() => {
    if (!aiWorkerEnabled) {
      setAiWorkerSummary('AI worker paused. Monitoring and targeting automation are disabled.');
      return;
    }

    const adsCoverage =
      allProducts.length > 0
        ? allProducts.filter((product) => Boolean(autoAdsByProduct[product.id])).length / allProducts.length
        : 0;
    const notificationReadiness = emailNotifications || smsNotifications ? 1 : 0;
    const conversionSignal = Math.min(1, (funnelStats.conversionRate || 0) / 5);
    const testingSignal = Object.keys(testMetrics).length > 0 ? 1 : 0;

    const healthScore = Math.round(
      (adsCoverage * 0.4 + notificationReadiness * 0.2 + conversionSignal * 0.2 + testingSignal * 0.2) * 100
    );

    const alerts = [];
    if (adsCoverage < 1) {
      alerts.push('Some products are missing full ad bundles. AI worker is filling gaps.');
    }
    if (!emailNotifications && !smsNotifications) {
      alerts.push('Both buyer notifications are disabled. Turn on at least one channel.');
    }
    if ((funnelStats.checkoutRate || 0) < 2) {
      alerts.push('Checkout rate is low. AI worker recommends stronger urgency and social proof.');
    }
    if (allProducts.length < 3) {
      alerts.push('Catalog depth is low. Add more products to widen audience coverage.');
    }

    const averageLivePrice =
      allProducts.reduce((sum, product) => sum + getDiscountedPrice(product.suggestedPrice), 0) /
      Math.max(1, allProducts.length);
    if (averageLivePrice < 6) {
      alerts.push('Average live price is low. AI worker recommends raising prices for healthier margins.');
    }

    const plans = allProducts
      .map((product) => {
        const strategy = getAiAudienceStrategy(product);
        const demandScore = getAutomationDemandScore(product);
        const adBundle = autoAdsByProduct[product.id];
        const bestChannel = demandScore > 90 ? 'TikTok + Instagram Reels' : demandScore > 80 ? 'Instagram Reels + YouTube Shorts' : 'Pinterest + Facebook Groups';
        const livePrice = getDiscountedPrice(product.suggestedPrice);

        return {
          id: product.id,
          name: product.name,
          audience: strategy.audience,
          approach: strategy.approach,
          channel: bestChannel,
          demandScore,
          livePrice,
          headline: adBundle?.headlineA || buildAdHeadline(product, 'A', livePrice),
          adQualityScore: adBundle?.qualityScore || 0
        };
      })
      .sort((a, b) => b.demandScore - a.demandScore)
      .slice(0, 8);

    const actions = plans.map((plan) => {
      if (plan.demandScore >= 90 && plan.adQualityScore >= 80) {
        return { productId: plan.id, productName: plan.name, action: 'BOOST', reason: 'High demand + high ad quality' };
      }
      if (plan.demandScore < 72 || plan.adQualityScore < 65) {
        return { productId: plan.id, productName: plan.name, action: 'REWORK', reason: 'Needs stronger demand-fit or ad quality' };
      }
      return { productId: plan.id, productName: plan.name, action: 'MAINTAIN', reason: 'Stable performance profile' };
    });

    setAiWorkerHealthScore(healthScore);
    setAiWorkerAlerts(alerts);
    setAiAudiencePlans(plans);
    setAiExecutionActions(actions);

    if (plans[0]) {
      setAiWorkerSummary(
        `AI worker active in ${activeMarket.label}: prioritizing ${plans[0].name} for ${plans[0].audience.toLowerCase()} with ${plans[0].adQualityScore}/100 ad quality.`
      );
    } else {
      setAiWorkerSummary('AI worker active and waiting for product and traffic signals.');
    }
  }, [
    aiWorkerEnabled,
    allProducts,
    autoAdsByProduct,
    funnelStats.checkoutRate,
    funnelStats.conversionRate,
    emailNotifications,
    smsNotifications,
    testMetrics,
    activeMarket.label,
    activeMarket,
    globalMarket
  ]);

  useEffect(() => {
    if (!aiWorkerEnabled || !notificationEmail) {
      return;
    }

    const dailyKey = `ai-daily-report:${new Date().toISOString().slice(0, 10)}`;
    if (localStorage.getItem(dailyKey)) {
      return;
    }

    const topAction = aiExecutionActions[0];
    const body = {
      to: notificationEmail,
      subject: `AI Store Report: ${storeName} (${activeMarket.label})`,
      productName: topAction ? `Top Action: ${topAction.productName} (${topAction.action})` : 'No actions yet',
      amount: fmtMoney(passiveIncomeMetrics.totalRevenue || 0),
      timestamp: new Date().toLocaleString(),
      storeName
    };

    fetch(`${API_BASE_URL}/api/notifications/email`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify(body)
    })
      .then(() => {
        localStorage.setItem(dailyKey, '1');
        setAiReportStatus(`Daily AI report sent to ${notificationEmail}.`);
      })
      .catch(() => {
        setAiReportStatus('Daily AI report failed to send.');
      });
  }, [
    aiWorkerEnabled,
    notificationEmail,
    storeName,
    activeMarket.label,
    aiExecutionActions,
    passiveIncomeMetrics.totalRevenue
  ]);

  useEffect(() => {
    setSelectedProducts((prev) =>
      allProducts.map((item) => {
        const existing = prev.find((p) => p.id === item.id);
        return {
          ...item,
          listingPrice: Number(existing?.listingPrice || item.suggestedPrice) > 0
            ? Number(existing?.listingPrice || item.suggestedPrice)
            : item.suggestedPrice
        };
      })
    );
  }, [allProducts]);

  useEffect(() => {
    const carouselTimer = setInterval(() => {
      setCarouselIndex((prev) => (prev + 1) % Math.max(1, allProducts.length));
    }, 5000);

    return () => clearInterval(carouselTimer);
  }, [allProducts.length]);

  useEffect(() => {
    const adVariantTimer = setInterval(() => {
      setAdVariant((prev) => (prev === 'A' ? 'B' : 'A'));
    }, 12000);

    return () => clearInterval(adVariantTimer);
  }, []);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const ref = (params.get('ref') || '').trim().toUpperCase();

    if (!ref) {
      return;
    }

    setActiveRefCode(ref);
    setAffiliateCode(ref);

    const dedupeKey = `affiliate-click:${ref}`;
    if (sessionStorage.getItem(dedupeKey)) {
      return;
    }

    fetch(`${API_BASE_URL}/api/affiliate/click`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        code: ref,
        page: window.location.pathname,
        source: params.get('utm_source') || 'affiliate-link'
      })
    })
      .then(() => {
        sessionStorage.setItem(dedupeKey, '1');
      })
      .catch(() => {
        // Non-critical tracking event.
      });
  }, []);

  useEffect(() => {
    const storageKey = 'launch-offer-deadline';
    const saved = localStorage.getItem(storageKey);
    const now = Date.now();

    if (saved && Number(saved) > now) {
      setOfferDeadline(Number(saved));
      return;
    }

    const nextDeadline = now + 1000 * 60 * 60 * 48;
    localStorage.setItem(storageKey, String(nextDeadline));
    setOfferDeadline(nextDeadline);
  }, []);

  useEffect(() => {
    if (!offerDeadline) {
      return undefined;
    }

    const computeCountdown = () => {
      const remaining = offerDeadline - Date.now();

      if (remaining <= 0) {
        setOfferExpired(true);
        setOfferCountdown('00h 00m 00s');
        return;
      }

      const hours = Math.floor(remaining / (1000 * 60 * 60));
      const minutes = Math.floor((remaining % (1000 * 60 * 60)) / (1000 * 60));
      const seconds = Math.floor((remaining % (1000 * 60)) / 1000);

      const formatted = `${String(hours).padStart(2, '0')}h ${String(minutes).padStart(2, '0')}m ${String(
        seconds
      ).padStart(2, '0')}s`;

      setOfferExpired(false);
      setOfferCountdown(formatted);
    };

    computeCountdown();
    const timer = setInterval(computeCountdown, 1000);

    return () => clearInterval(timer);
  }, [offerDeadline]);

  // Persist test metrics to localStorage
  useEffect(() => {
    localStorage.setItem('ab-test-metrics', JSON.stringify(testMetrics));
  }, [testMetrics]);

  // Load test metrics from localStorage
  useEffect(() => {
    try {
      const saved = localStorage.getItem('ab-test-metrics');
      if (saved) {
        setTestMetrics(JSON.parse(saved));
      }
    } catch {
      // Ignore malformed data
    }
  }, []);

  // Persist product tests to localStorage
  useEffect(() => {
    localStorage.setItem('product-tests', JSON.stringify(productTests));
  }, [productTests]);

  // Load product tests from localStorage
  useEffect(() => {
    try {
      const saved = localStorage.getItem('product-tests');
      if (saved) {
        setProductTests(JSON.parse(saved));
      }
    } catch {
      // Ignore malformed data
    }
  }, []);

  // Persist active test variants to localStorage
  useEffect(() => {
    localStorage.setItem('active-test-variants', JSON.stringify(activeTestVariants));
  }, [activeTestVariants]);

  // Load active test variants from localStorage
  useEffect(() => {
    try {
      const saved = localStorage.getItem('active-test-variants');
      if (saved) {
        setActiveTestVariants(JSON.parse(saved));
      }
    } catch {
      // Ignore malformed data
    }
  }, []);

  // Persist passive income metrics to localStorage
  useEffect(() => {
    localStorage.setItem('passive-income-metrics', JSON.stringify(passiveIncomeMetrics));
  }, [passiveIncomeMetrics]);

  // Load passive income metrics from localStorage
  useEffect(() => {
    try {
      const saved = localStorage.getItem('passive-income-metrics');
      if (saved) {
        setPassiveIncomeMetrics(JSON.parse(saved));
      }
    } catch {
      // Ignore malformed data
    }
  }, []);

  // Persist sales history to localStorage
  useEffect(() => {
    localStorage.setItem('sales-history', JSON.stringify(salesHistory.slice(0, 100)));
  }, [salesHistory]);

  // Load sales history from localStorage
  useEffect(() => {
    try {
      const saved = localStorage.getItem('sales-history');
      if (saved) {
        setSalesHistory(JSON.parse(saved));
      }
    } catch {
      // Ignore malformed data
    }
  }, []);

  // Update revenue projections whenever metrics change
  useEffect(() => {
    const projections = calculateProjections();
    setRevenueProjections(projections);
    setTopSellingProducts(getTopSellingProducts());
  }, [passiveIncomeMetrics]);

  const filteredProducts = allProducts.filter((item) => {
    const matchesNiche = niche === 'All' || item.niche === niche;
    const matchesQuery = `${item.name} ${item.description}`
      .toLowerCase()
      .includes(query.toLowerCase());

    return matchesNiche && matchesQuery;
  });

  const globalPriorityProducts = [...filteredProducts].sort(
    (a, b) => getAutomationDemandScore(b) - getAutomationDemandScore(a)
  );

  const globalTopOpportunities = globalPriorityProducts.slice(0, 4);

  useEffect(() => {
    if (!autopilotEnabled) {
      setGlobalAutopilotNote('Autopilot paused. Manual controls are active.');
      return;
    }

    const totalConversionsA = Object.entries(testMetrics)
      .filter(([key]) => key.endsWith('-A'))
      .reduce((sum, [, metrics]) => sum + (metrics.conversions || 0), 0);
    const totalConversionsB = Object.entries(testMetrics)
      .filter(([key]) => key.endsWith('-B'))
      .reduce((sum, [, metrics]) => sum + (metrics.conversions || 0), 0);

    const winningVariant = totalConversionsB > totalConversionsA ? 'B' : 'A';
    if (winningVariant !== adVariant) {
      setAdVariant(winningVariant);
    }

    const nextDiscount = funnelStats.checkoutRate < 2 ? 20 : funnelStats.checkoutRate < 4 ? 15 : 10;
    if (nextDiscount !== activeDiscountPercent) {
      setActiveDiscountPercent(nextDiscount);
      setCouponStatus(`Autopilot set ${nextDiscount}% off for better conversion in ${activeMarket.label}.`);
    }

    const leader = globalTopOpportunities[0];
    if (leader) {
      setGlobalAutopilotNote(
        `Autopilot prioritizing ${leader.name} in ${activeMarket.label}. Demand score ${getAutomationDemandScore(leader)}/100.`
      );
    }
  }, [
    autopilotEnabled,
    testMetrics,
    funnelStats.checkoutRate,
    adVariant,
    activeDiscountPercent,
    activeMarket.label,
    globalTopOpportunities
  ]);

  const updateListingPrice = (id, newPrice) => {
    const parsed = Number.parseFloat(newPrice);
    setSelectedProducts((prev) =>
      prev.map((item) =>
        item.id === id
          ? { ...item, listingPrice: Number.isFinite(parsed) && parsed > 0 ? parsed : 0 }
          : item
      )
    );
  };

  const savePriceUpdate = async (itemId, price) => {
    if (!adminToken.trim()) {
      setPricingStatus('Add your admin token before saving pricing changes.');
      return;
    }

    const nextPrice = Number.parseFloat(price);
    if (!Number.isFinite(nextPrice) || nextPrice <= 0) {
      setPricingStatus('Price must be greater than 0.');
      return;
    }

    try {
      const response = await fetch(`${API_BASE_URL}/api/admin/pricing?token=${encodeURIComponent(adminToken.trim())}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ itemId, price: nextPrice })
      });

      if (!response.ok) {
        throw new Error('Could not save this price. Check token/API and retry.');
      }

      const payload = await response.json();
      if (payload?.prices && typeof payload.prices === 'object') {
        setPricingOverrides(payload.prices);
      }

      setPricingStatus('Price updated successfully.');
    } catch (error) {
      setPricingStatus(error.message || 'Could not save this price.');
    }
  };

  const saveAllPricingChanges = async () => {
    if (!adminToken.trim()) {
      setPricingStatus('Add your admin token before saving pricing changes.');
      return;
    }

    setPricingStatus('Saving all product prices...');

    let updatedCount = 0;
    for (const item of selectedProducts) {
      const nextPrice = Number.parseFloat(item.listingPrice);
      if (!Number.isFinite(nextPrice) || nextPrice <= 0) {
        continue;
      }

      try {
        const response = await fetch(`${API_BASE_URL}/api/admin/pricing?token=${encodeURIComponent(adminToken.trim())}`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({ itemId: item.id, price: nextPrice })
        });

        if (response.ok) {
          const payload = await response.json();
          if (payload?.prices && typeof payload.prices === 'object') {
            setPricingOverrides(payload.prices);
          }
          updatedCount += 1;
        }
      } catch {
        // Continue so one failed item does not block all remaining updates.
      }
    }

    setPricingStatus(`Saved ${updatedCount} product prices.`);
  };

  const loadPricingSuggestions = async () => {
    if (!adminToken.trim()) {
      setPricingStatus('Add your admin token before loading AI pricing suggestions.');
      return;
    }

    setIsLoadingPricingSuggestions(true);
    setPricingStatus('Generating smart pricing suggestions...');

    try {
      const response = await fetch(
        `${API_BASE_URL}/api/admin/pricing/suggestions?token=${encodeURIComponent(adminToken.trim())}`,
        {
          method: 'POST'
        }
      );

      if (!response.ok) {
        throw new Error('Could not generate pricing suggestions.');
      }

      const payload = await response.json();
      const suggestions = Array.isArray(payload?.suggestions) ? payload.suggestions : [];
      setPricingSuggestions(suggestions);
      setPricingStatus(`AI generated ${suggestions.length} pricing suggestions.`);
    } catch (error) {
      setPricingStatus(error.message || 'Could not generate pricing suggestions.');
      setPricingSuggestions([]);
    } finally {
      setIsLoadingPricingSuggestions(false);
    }
  };

  const applySuggestedPricing = async () => {
    if (!adminToken.trim()) {
      setPricingStatus('Add your admin token before applying AI suggestions.');
      return;
    }

    setPricingStatus('Applying high-confidence pricing suggestions...');

    try {
      const response = await fetch(
        `${API_BASE_URL}/api/admin/pricing/apply-suggestions?token=${encodeURIComponent(adminToken.trim())}`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({ minConfidence: 'medium' })
        }
      );

      if (!response.ok) {
        throw new Error('Could not apply AI suggestions.');
      }

      const payload = await response.json();
      if (payload?.pricing?.prices && typeof payload.pricing.prices === 'object') {
        setPricingOverrides(payload.pricing.prices);
      }

      setPricingStatus(`Applied ${payload.appliedCount || 0} AI pricing updates.`);
      await loadPricingSuggestions();
    } catch (error) {
      setPricingStatus(error.message || 'Could not apply AI suggestions.');
    }
  };

  const addCustomProduct = () => {
    if (!newProduct.name.trim() || !newProduct.description.trim()) {
      return;
    }

    const safeId = `${newProduct.name
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-+|-+$/g, '')}-${Date.now().toString().slice(-6)}`;

    const product = {
      id: safeId,
      name: newProduct.name.trim(),
      niche: newProduct.niche.trim() || 'General',
      format: newProduct.format.trim() || 'PDF',
      rights: 'PLR',
      sourceCost: '$0',
      demand: 'High',
      dailyNeed: newProduct.dailyNeed.trim() || 'Helps buyers solve a practical daily challenge.',
      suggestedPrice: Number(newProduct.suggestedPrice) > 0 ? Number(newProduct.suggestedPrice) : 9,
      deliveryAsset: newProduct.deliveryAsset.trim() || 'https://example.com/downloads/new-product.zip',
      source: newProduct.source.trim() || 'https://www.idplr.com/',
      description: newProduct.description.trim()
    };

    setCustomProducts((prev) => [product, ...prev]);
    createAutomatedAdsForProduct(product, 'created');
    setNewProduct({
      name: '',
      niche: 'General',
      format: 'PDF',
      suggestedPrice: 9,
      description: '',
      dailyNeed: 'Helps buyers solve a practical day-to-day problem quickly.',
      source: 'https://www.idplr.com/',
      deliveryAsset: 'https://example.com/downloads/new-product.zip'
    });
  };

  const startEditProduct = (product) => {
    setEditingProduct({ ...product });
  };

  const saveEditProduct = () => {
    if (!editingProduct || !editingProduct.name.trim() || !editingProduct.description.trim()) {
      return;
    }

    const updatedProduct = {
      ...editingProduct,
      name: editingProduct.name.trim(),
      niche: editingProduct.niche.trim() || 'General',
      format: editingProduct.format.trim() || 'PDF',
      suggestedPrice: Number(editingProduct.suggestedPrice) > 0 ? Number(editingProduct.suggestedPrice) : 9,
      description: editingProduct.description.trim(),
      deliveryAsset: editingProduct.deliveryAsset.trim() || 'https://example.com/downloads/new-product.zip'
    };

    setCustomProducts((prev) =>
      prev.map((item) =>
        item.id === editingProduct.id
          ? updatedProduct
          : item
      )
    );
    createAutomatedAdsForProduct(updatedProduct, 'updated');
    setEditingProduct(null);
  };

  const deleteCustomProduct = (id) => {
    setCustomProducts((prev) => prev.filter((item) => item.id !== id));
    setAutoAdsByProduct((prev) => {
      const next = { ...prev };
      delete next[id];
      return next;
    });
    setDeleteConfirm(null);
  };

  const loadMetrics = async () => {
    if (!adminToken.trim()) {
      setMetricsError('Enter your admin token to load sales metrics.');
      return;
    }

    setMetricsError('');
    setIsLoadingMetrics(true);

    try {
      const response = await fetch(
        `${API_BASE_URL}/api/admin/metrics?token=${encodeURIComponent(adminToken.trim())}`
      );

      if (!response.ok) {
        throw new Error('Could not load metrics. Check API URL and admin token.');
      }

      const payload = await response.json();
      setMetrics(payload);
    } catch (error) {
      setMetricsError(error.message);
      setMetrics(null);
    } finally {
      setIsLoadingMetrics(false);
    }
  };

  const loadGrowthData = async () => {
    if (!adminToken.trim()) {
      setGrowthMessage('Enter admin token to load growth stats.');
      return;
    }

    try {
      const [funnelResponse, leadsResponse, affiliateResponse] = await Promise.all([
        fetch(`${API_BASE_URL}/api/admin/funnel?token=${encodeURIComponent(adminToken.trim())}`),
        fetch(`${API_BASE_URL}/api/admin/leads?token=${encodeURIComponent(adminToken.trim())}`),
        fetch(`${API_BASE_URL}/api/admin/affiliate-clicks?token=${encodeURIComponent(adminToken.trim())}`)
      ]);

      if (funnelResponse.ok) {
        const funnelPayload = await funnelResponse.json();
        setFunnelStats(funnelPayload);
      }

      if (leadsResponse.ok) {
        const leadsPayload = await leadsResponse.json();
        setLeadCount(leadsPayload.totalLeads || 0);
        setRecentLeads(leadsPayload.recentLeads || []);
      }

      if (affiliateResponse.ok) {
        const affiliatePayload = await affiliateResponse.json();
        setAffiliateClickSummary(affiliatePayload.summary || []);
      }

      setGrowthMessage('Growth analytics refreshed.');
    } catch {
      setGrowthMessage('Could not load growth analytics.');
    }
  };

  const exportStorefrontHtml = () => {
    const productsMarkup = selectedProducts
          .map(
            (item) => `
            <article class="card">
              <h3>${escapeHtml(item.name)}</h3>
              <p>${escapeHtml(item.description)}</p>
              <ul>
                <li><strong>Niche:</strong> ${escapeHtml(item.niche)}</li>
                <li><strong>Format:</strong> ${escapeHtml(item.format)}</li>
                <li><strong>Rights:</strong> ${escapeHtml(item.rights)}</li>
                <li><strong>Price:</strong> ${escapeHtml(fmtMoney(item.listingPrice))}</li>
              </ul>
              <a
                class="cta"
                href="${escapeHtml(createPayPalCheckoutUrl(item, item.listingPrice))}"
                target="_blank"
                rel="noreferrer"
              >
                Buy with PayPal
              </a>
            </article>`
          )
          .join('');

    const html = `<!doctype html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>${escapeHtml(storeName)}</title>
  <style>
    body {
      margin: 0;
      font-family: Arial, sans-serif;
      background: linear-gradient(130deg, #fff9f1, #eef7ff);
      color: #112238;
    }
    main {
      max-width: 980px;
      margin: 0 auto;
      padding: 40px 20px 80px;
    }
    .hero {
      background: #ffffff;
      border-radius: 16px;
      padding: 24px;
      box-shadow: 0 20px 45px rgba(17, 34, 56, 0.1);
      margin-bottom: 24px;
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 16px;
    }
    .card {
      background: #ffffff;
      border-radius: 14px;
      padding: 16px;
      box-shadow: 0 16px 30px rgba(17, 34, 56, 0.08);
    }
    .cta {
      display: inline-block;
      margin-top: 12px;
      border: none;
      border-radius: 10px;
      padding: 10px 14px;
      background: #ff5c3d;
      color: #fff;
      font-weight: 700;
      text-decoration: none;
      cursor: pointer;
    }
    ul {
      padding-left: 18px;
      margin: 0;
    }
  </style>
</head>
<body>
  <main>
    <section class="hero">
      <h1>${escapeHtml(storeName)}</h1>
      <p>${escapeHtml(tagline)}</p>
      <small>Generated by your marketplace dashboard.</small>
    </section>
    <section class="grid">
      ${productsMarkup}
    </section>
  </main>
</body>
</html>`;

    const blob = new Blob([html], { type: 'text/html' });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = 'digital-storefront.html';
    anchor.click();
    URL.revokeObjectURL(url);
  };

  const generatePlatformPaymentLink = async () => {
    if (!platformApiKey.trim()) {
      setPlatformError('Enter your platform API key to generate payment links.');
      return;
    }

    setPlatformError('');

    try {
      const response = await fetch(`${API_BASE_URL}/api/payments/platform-link`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'x-platform-key': platformApiKey.trim()
        },
        body: JSON.stringify({
          platform: platformName,
          itemName: platformItemName,
          itemNumber: platformItemId,
          amount: Number(platformAmount),
          currency: PAYPAL_CURRENCY,
          notifyUrl: `${API_BASE_URL}/api/paypal/ipn`
        })
      });

      if (!response.ok) {
        throw new Error('Could not generate payment link. Check platform key and fields.');
      }

      const data = await response.json();
      setPlatformPaymentLink(data.paypalUrl);
    } catch (error) {
      setPlatformError(error.message);
      setPlatformPaymentLink('');
    }
  };

  const captureLead = (event) => {
    event.preventDefault();

    if (!leadEmail.trim() || !leadEmail.includes('@')) {
      setLeadStatus('Enter a valid email to unlock the starter product list.');
      return;
    }

    fetch(`${API_BASE_URL}/api/leads`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({ email: leadEmail.trim(), source: 'lead-magnet' })
    }).catch(() => {
      // Lead capture is still considered successful for UX, even if API call fails.
    });

    trackAnalyticsEvent('lead_capture', {
      label: 'daily-seller-starter-kit',
      context: 'lead-panel'
    });

    setLeadStatus('Success! Lead captured. Send your free starter kit to this email from your email tool.');
    setLeadEmail('');
  };

  const buildAffiliateStoreLink = () => `${WEB_BASE_URL}/?ref=${encodeURIComponent(affiliateCode.trim() || 'PARTNER01')}`;

  const sendSequenceEmail = async () => {
    if (!adminToken.trim()) {
      setSequenceStatus('Add your admin token before sending sequence emails.');
      return;
    }

    if (!sequenceRecipient.trim() || !sequenceRecipient.includes('@')) {
      setSequenceStatus('Enter a valid recipient email.');
      return;
    }

    try {
      const response = await fetch(
        `${API_BASE_URL}/api/email/sequence/send?token=${encodeURIComponent(adminToken.trim())}`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            sequenceId,
            toEmail: sequenceRecipient,
            firstName: sequenceFirstName
          })
        }
      );

      if (!response.ok) {
        const payload = await response.json();
        throw new Error(payload.error || 'Sequence email failed.');
      }

      setSequenceStatus('Sequence email sent successfully.');
    } catch (error) {
      setSequenceStatus(error.message);
    }
  };

  const highDemandCount = allProducts.filter((item) => item.demand !== 'Medium').length;
  const averageLivePrice =
    allProducts.reduce((sum, item) => sum + getDiscountedPrice(item.suggestedPrice), 0) /
    Math.max(1, allProducts.length);
  const featuredProduct = allProducts[0] || FREE_RESELL_PRODUCTS[0];
  const carouselProduct = allProducts[carouselIndex] || featuredProduct;
  const topProductSalesMap = new Map(
    (metrics?.topProducts || []).map((item) => [item.itemNumber, item.salesCount])
  );
  const monthlyProgress = metrics ? Math.min((metrics.totalRevenue / goalMonthlyRevenue) * 100, 100) : 0;
  const annualProgress = metrics ? Math.min((metrics.totalRevenue / goalAnnualRevenue) * 100, 100) : 0;

  if (!isAdminAuthenticated) {
    return (
      <main className="market-app">
        <section className="public-topbar" aria-label="Store top bar">
          <h1>{storeName}</h1>
          <form className="admin-login-inline" onSubmit={handleAdminLogin}>
            <input
              value={adminUsernameInput}
              onChange={(event) => setAdminUsernameInput(event.target.value)}
              placeholder="Admin username"
              aria-label="Admin username"
            />
            <input
              type="password"
              value={adminPasswordInput}
              onChange={(event) => setAdminPasswordInput(event.target.value)}
              placeholder="Admin access key"
              aria-label="Admin access key"
            />
            <button type="submit">Admin Login</button>
          </form>
          {adminAuthError ? <p className="error-copy">{adminAuthError}</p> : null}
        </section>

        <section className="hero-panel public-hero" aria-label="Customer storefront hero">
          <p className="eyebrow">Instant Digital Access</p>
          <h1>Choose your product and check out in under 60 seconds</h1>
          <p>
            Every product below includes a free niche-specific ad preview so customers can clearly see
            what they are buying before checkout.
          </p>
          <div className="trust-strip" aria-label="Customer trust highlights">
            {TRUST_SIGNALS.map((item) => (
              <article key={`public-trust-${item.id}`}>
                <strong>{item.title}</strong>
                <span>{item.detail}</span>
              </article>
            ))}
          </div>
        </section>

        <section className="proof-panel" aria-label="Customer social proof">
          {SOCIAL_PROOF.map((item) => (
            <article key={`public-proof-${item.id}`}>
              <p>"{item.quote}"</p>
              <span>{item.author}</span>
            </article>
          ))}
        </section>

        <section className="grid-panel" aria-label="Digital products catalog" id="catalog">
          {globalPriorityProducts.map((item) => {
            const livePrice = getDiscountedPrice(item.suggestedPrice);
            const adBundle = autoAdsByProduct[item.id];
            const visual = NICHE_VISUALS[item.niche] || { emoji: '⭐', angle: 'High-conversion digital offer' };
            const strategy = getAiAudienceStrategy(item);
            const liveCaptions = Object.entries(adBundle?.primaryCaptions || buildAdCaptions(item)).slice(0, 2);
            const liveAdDetails = getNicheLiveAdDetails(item);

            return (
              <article key={`public-${item.id}`} className="product-card public-product-card">
                <div className="product-head">
                  <p>{item.niche}</p>
                  <span>{item.demand} demand</span>
                </div>
                <h2>{item.name}</h2>
                <p>{item.description}</p>
                <ul>
                  <li>Format: {item.format}</li>
                  <li>Daily use case: {item.dailyNeed}</li>
                </ul>

                <div className="live-ad-block" aria-label={`${item.name} live ad details`}>
                  <p className="eyebrow">Live Ad For {item.niche}</p>
                  <p className="free-preview-note">Free preview for customers. No signup required.</p>
                  <div className="live-ad-headline-wrap">
                    <span>{visual.emoji}</span>
                    <p className="ad-headline">{adBundle?.headlineA || buildAdHeadline(item, 'A', livePrice)}</p>
                  </div>
                  <p className="small-copy">Creative angle: {adBundle?.visualBrief || visual.angle}</p>
                  <p className="small-copy">Built for: {strategy.audience}</p>
                  <div className="live-ad-insight-grid">
                    <p><strong>Best for:</strong> {liveAdDetails.buyerType}</p>
                    <p><strong>Promise:</strong> {liveAdDetails.promise}</p>
                    <p><strong>Why it converts:</strong> {liveAdDetails.proofPoint}</p>
                  </div>
                  <ul className="live-ad-include-list">
                    {liveAdDetails.includes.map((feature) => (
                      <li key={`include-${item.id}-${feature}`}>{feature}</li>
                    ))}
                  </ul>
                  <ul className="ad-caption-list">
                    {liveCaptions.map(([channel, caption]) => (
                      <li key={`live-ad-${item.id}-${channel}`}>
                        <strong>{channel}:</strong> {caption}
                      </li>
                    ))}
                  </ul>
                  <details className="free-preview-details">
                    <summary>See full free product preview</summary>
                    <p>
                      You are viewing the same product positioning customers use before checkout.
                      This preview is free and helps confirm fit before purchase.
                    </p>
                  </details>
                </div>

                <div className="price-band">
                  <strong>{fmtMoney(livePrice)}</strong>
                  <small>Instant access</small>
                </div>
                <a
                  href={createPayPalCheckoutUrl(item, livePrice)}
                  target="_blank"
                  rel="noreferrer"
                  onClick={() => trackFunnelEvent('checkout_click')}
                >
                  Buy Instant Access
                </a>
              </article>
            );
          })}
        </section>
      </main>
    );
  }

  return (
    <main className="market-app">
      <section className="admin-session-bar" aria-label="Admin session">
        <p>Admin mode: {ADMIN_OWNER_USERNAME}</p>
        <button type="button" onClick={handleAdminLogout}>Logout</button>
      </section>
      <section className="global-sale-strip" aria-label="All products sale banner">
        <p>
          Instant-access digital products are live now. {activeDiscountPercent > 0 ? `${activeDiscountPercent}% off is active today.` : 'Use a coupon for extra savings.'}
        </p>
        <a
          href="#catalog"
          onClick={() => trackAnalyticsEvent('hero_navigation', { label: 'shop-all-products', context: 'sale-strip' })}
        >
          Shop All Products
        </a>
      </section>

      <section className="hero-panel">
        <p className="eyebrow">Sell Digital Products Faster</p>
        <h1>Get buyers from first click to PayPal checkout with less friction</h1>
        <p>
          Browse conversion-ready digital offers, promote them with stronger copy, and route buyers into instant
          checkout links that are already live.
        </p>
        <div className="trust-strip" aria-label="Store trust signals">
          {TRUST_SIGNALS.map((item) => (
            <article key={item.id}>
              <strong>{item.title}</strong>
              <span>{item.detail}</span>
            </article>
          ))}
        </div>
        <div className="hero-cta-row">
          <a
            href="#catalog"
            onClick={() => trackAnalyticsEvent('hero_navigation', { label: 'start-selling-now', context: 'hero-primary' })}
          >
            Start Selling Now
          </a>
          <a
            href={createPayPalCheckoutUrl(featuredProduct, getDiscountedPrice(featuredProduct.suggestedPrice))}
            target="_blank"
            rel="noreferrer"
            onClick={() => {
              trackFunnelEvent('checkout_click');
              trackAnalyticsEvent('hero_checkout_click', {
                productId: featuredProduct.id,
                label: featuredProduct.name,
                context: 'hero-secondary'
              });
            }}
          >
            Buy Featured Product ({fmtMoney(getDiscountedPrice(featuredProduct.suggestedPrice))})
          </a>
        </div>
        <div className="coupon-bar">
          <input
            value={couponInput}
            onChange={(event) => setCouponInput(event.target.value.toUpperCase())}
            placeholder="Enter coupon code"
          />
          <button
            type="button"
            onClick={() => {
              applyCoupon();
              trackAnalyticsEvent('coupon_apply', {
                label: couponInput.trim().toUpperCase(),
                context: 'hero-coupon'
              });
            }}
          >
            Apply Coupon
          </button>
          {couponStatus ? <p className="small-copy">{couponStatus}</p> : null}
        </div>
        <p className="urgency-chip">
          {offerExpired ? 'Launch offer ended' : `Launch offer ends in ${offerCountdown}`}
        </p>
        <div className="impact-strip" aria-label="Marketplace impact metrics">
          <article>
            <h3>{allProducts.length}+</h3>
            <p>Ready-to-sell digital products</p>
          </article>
          <article>
            <h3>{highDemandCount}</h3>
            <p>High-demand categories included</p>
          </article>
          <article>
            <h3>{fmtMoney(averageLivePrice)}</h3>
            <p>Average recommended sell price</p>
          </article>
          <article>
            <h3>Instant</h3>
            <p>PayPal checkout activation</p>
          </article>
        </div>
        <div className="legal-note">
          All products in this catalog are configured as PLR for resale, rebrand, and profit-focused selling.
        </div>
        <div className="featured-carousel" aria-label="Featured product carousel">
          <p className="eyebrow">Trending Right Now</p>
          <h3>{carouselProduct.name}</h3>
          <p>{carouselProduct.description}</p>
          <a
            href={createPayPalCheckoutUrl(carouselProduct, getDiscountedPrice(carouselProduct.suggestedPrice))}
            target="_blank"
            rel="noreferrer"
            onClick={() => {
              trackFunnelEvent('checkout_click');
              trackAnalyticsEvent('featured_product_click', {
                productId: carouselProduct.id,
                label: carouselProduct.name,
                context: 'featured-carousel'
              });
            }}
          >
            Get It Now ({fmtMoney(getDiscountedPrice(carouselProduct.suggestedPrice))})
          </a>
        </div>
      </section>

      <section className="quick-start-panel" aria-label="Quick start guide">
        <div>
          <p className="eyebrow">How It Works</p>
          <h2>Turn store visitors into buyers with a simpler path to checkout</h2>
        </div>
        <div className="quick-start-grid">
          {QUICK_START_STEPS.map((item) => (
            <article key={item.id}>
              <strong>{item.title}</strong>
              <p>{item.detail}</p>
            </article>
          ))}
        </div>
      </section>

      <section className="proof-panel" aria-label="Social proof and trust">
        {SOCIAL_PROOF.map((item) => (
          <article key={item.id}>
            <p>"{item.quote}"</p>
            <span>{item.author}</span>
          </article>
        ))}
      </section>

      {publicAnalyticsSummary ? (
        <section className="activity-panel" aria-label="Live store activity">
          <div>
            <p className="eyebrow">Live Store Activity</p>
            <h2>See what visitors are doing on the storefront</h2>
          </div>
          <div className="activity-grid">
            <article>
              <strong>{publicAnalyticsSummary.pageViews || 0}</strong>
              <span>Page views tracked</span>
            </article>
            <article>
              <strong>{publicAnalyticsSummary.checkoutClicks || 0}</strong>
              <span>Checkout clicks tracked</span>
            </article>
            <article>
              <strong>{publicAnalyticsSummary.quickViews || 0}</strong>
              <span>Quick views opened</span>
            </article>
            <article>
              <strong>{publicAnalyticsSummary.leadCaptures || 0}</strong>
              <span>Lead captures recorded</span>
            </article>
          </div>
          <div className="activity-details-grid">
            <article>
              <h3>Popular interactions</h3>
              <ul>
                {(publicAnalyticsSummary.topEvents || []).slice(0, 4).map((item) => (
                  <li key={`event-${item.eventType}`}>
                    <strong>{EVENT_LABELS[item.eventType] || item.eventType}</strong> {item.count}
                  </li>
                ))}
              </ul>
            </article>
            <article>
              <h3>Most viewed products</h3>
              <ul>
                {(publicAnalyticsSummary.topProducts || []).slice(0, 4).map((item) => {
                  const product = allProducts.find((candidate) => candidate.id === item.productId);
                  return (
                    <li key={`product-${item.productId}`}>
                      <strong>{product?.name || item.productId}</strong> {item.count}
                    </li>
                  );
                })}
              </ul>
            </article>
          </div>
        </section>
      ) : null}

      <section className="lead-panel" aria-label="Lead magnet signup">
        <div>
          <p className="eyebrow">Free Lead Magnet</p>
          <h2>Get the Daily Seller Starter Kit</h2>
          <p>
            Get a faster start with a simple free-offer strategy, starter funnel ideas, and product positioning
            prompts you can use immediately.
          </p>
        </div>
        <form onSubmit={captureLead}>
          <input
            type="email"
            placeholder="Enter your best email"
            value={leadEmail}
            onChange={(event) => setLeadEmail(event.target.value)}
          />
          <button type="submit">Send Me The Free Kit</button>
        </form>
        {leadStatus ? <p className="small-copy">{leadStatus}</p> : null}
      </section>

      <section className="controls-panel" aria-label="Market filters">
        <input
          aria-label="Search products"
          type="search"
          value={query}
          onChange={(event) => {
            const nextQuery = event.target.value;
            setQuery(nextQuery);
            if (nextQuery.trim().length >= 3) {
              trackAnalyticsEvent('catalog_search', {
                label: nextQuery.trim().toLowerCase(),
                context: 'catalog-search'
              });
            }
          }}
          placeholder="Search by keyword..."
        />

        <div className="pill-group" role="tablist" aria-label="Filter by niche">
          {uniqueNiches.map((nicheValue) => (
            <button
              key={nicheValue}
              className={nicheValue === niche ? 'pill active' : 'pill'}
              onClick={() => {
                setNiche(nicheValue);
                trackAnalyticsEvent('catalog_filter', {
                  label: nicheValue,
                  context: 'niche-filter'
                });
              }}
              type="button"
            >
              {nicheValue}
            </button>
          ))}
        </div>
      </section>

      <section className="global-autopilot-panel" aria-label="Global automation engine">
        <div className="global-autopilot-head">
          <h2>Global Autopilot Engine</h2>
          <label className="toggle-row">
            <input
              type="checkbox"
              checked={autopilotEnabled}
              onChange={(event) => setAutopilotEnabled(event.target.checked)}
            />
            Enable full automation
          </label>
        </div>

        <div className="global-autopilot-controls">
          <label>
            Target market
            <select value={globalMarket} onChange={(event) => setGlobalMarket(event.target.value)}>
              {Object.entries(GLOBAL_MARKETS).map(([code, market]) => (
                <option key={code} value={code}>
                  {market.label} ({market.currency})
                </option>
              ))}
            </select>
          </label>
          <p className="small-copy">Active language profile: {activeMarket.language}</p>
          <p className="small-copy">{globalAutopilotNote}</p>
        </div>

        <div className="global-opportunity-grid">
          {globalTopOpportunities.map((item) => {
            const localizedPrice = getLocalizedPrice(getDiscountedPrice(item.suggestedPrice));
            const demandScore = getAutomationDemandScore(item);

            return (
              <article key={`global-${item.id}`} className="global-opportunity-card">
                <p className="eyebrow">Global Demand Score: {demandScore}/100</p>
                <h3>{item.name}</h3>
                <p>{item.description}</p>
                <p className="small-copy">Localized offer for {activeMarket.label}: {fmtMarketMoney(localizedPrice)}</p>
                <a
                  href={createPayPalCheckoutUrl(item, localizedPrice)}
                  target="_blank"
                  rel="noreferrer"
                  onClick={() => {
                    trackFunnelEvent('checkout_click');
                    trackTestMetric(item.id, 'click');
                    trackAnalyticsEvent('global_offer_click', {
                      productId: item.id,
                      label: item.name,
                      context: activeMarket.label
                    });
                  }}
                >
                  Launch Global Offer
                </a>
              </article>
            );
          })}
        </div>
      </section>

      <section className="ai-worker-panel" aria-label="AI worker command center">
        <div className="ai-worker-head">
          <h2>AI Worker Command Center</h2>
          <label className="toggle-row">
            <input
              type="checkbox"
              checked={aiWorkerEnabled}
              onChange={(event) => setAiWorkerEnabled(event.target.checked)}
            />
            AI worker on
          </label>
        </div>

        <p className="small-copy">{aiWorkerSummary}</p>

        <div className="ai-health-wrap">
          <p className="small-copy">Store health score: {aiWorkerHealthScore}/100</p>
          <div className="ai-health-bar">
            <span style={{ width: `${aiWorkerHealthScore}%` }}></span>
          </div>
          <p className="small-copy">
            AI maximizes performance continuously, but outcomes vary by market and audience response.
          </p>
          {aiReportStatus ? <p className="small-copy">{aiReportStatus}</p> : null}
        </div>

        {aiWorkerAlerts.length > 0 ? (
          <ul className="ai-alerts">
            {aiWorkerAlerts.map((alert, index) => (
              <li key={`ai-alert-${index}`}>{alert}</li>
            ))}
          </ul>
        ) : (
          <p className="small-copy">No critical alerts. Automation systems are operating normally.</p>
        )}

        <div className="ai-plan-grid">
          {aiAudiencePlans.map((plan) => (
            <article key={`ai-plan-${plan.id}`} className="ai-plan-card">
              <p className="eyebrow">Demand Score {plan.demandScore}/100</p>
              <h3>{plan.name}</h3>
              <p>
                <strong>Audience:</strong> {plan.audience}
              </p>
              <p>
                <strong>Approach:</strong> {plan.approach}
              </p>
              <p className="small-copy">
                Channel focus: {plan.channel} | Offer: {fmtMoney(plan.livePrice)}
              </p>
              <p className="small-copy">Ad quality: {plan.adQualityScore}/100</p>
              <p className="small-copy">Primary headline: {plan.headline}</p>
            </article>
          ))}
        </div>

        {aiExecutionActions.length > 0 ? (
          <div className="ai-actions-panel">
            <p className="eyebrow">AI Execution Queue</p>
            <ul>
              {aiExecutionActions.slice(0, 6).map((item) => (
                <li key={`action-${item.productId}`}>
                  <strong>{item.action}</strong> {item.productName} - {item.reason}
                </li>
              ))}
            </ul>
          </div>
        ) : null}

        <div className="ai-actions-panel">
          <p className="eyebrow">AI Ad Distribution</p>
          <p className="small-copy">
            Push AI-crafted campaigns to popular platforms so buyers discover your store and buy via your PayPal links.
          </p>
          <button type="button" onClick={pushAdsToPlatforms}>Push Ads To Popular Platforms</button>
          {adPushStatus ? <p className="small-copy">{adPushStatus}</p> : null}
          {adPushResults.length > 0 ? (
            <ul>
              {adPushResults.slice(0, 8).map((campaign) => (
                <li key={`push-${campaign.productId}`}>
                  <strong>{campaign.productName}</strong> {'->'} {campaign.platformCount} platforms | Link: {campaign.landingUrl}
                </li>
              ))}
            </ul>
          ) : null}
        </div>
      </section>

      <section className="grid-panel" aria-label="Digital products catalog" id="catalog">
        {globalPriorityProducts.map((item) => {
          const compareAt = offerExpired ? item.suggestedPrice : item.suggestedPrice + 18;
          const livePrice = getDiscountedPrice(item.suggestedPrice);

          return (
            <article key={item.id} className="product-card">
              <div className="product-head">
                <p>{item.niche}</p>
                <span>{item.sourceCost}</span>
              </div>
              {topProductSalesMap.has(item.id) ? (
                <p className="top-bought-badge">Most Bought Today ({topProductSalesMap.get(item.id)} sales)</p>
              ) : null}
              <h2>{item.name}</h2>
              <p>{item.description}</p>
              <ul>
                <li>Format: {item.format}</li>
                <li>Rights: {item.rights}</li>
                <li>Daily demand: {item.demand} ({getDemandScore(item.demand)}/100)</li>
                <li>Best use: {item.dailyNeed}</li>
                <li>Suggested sell price: ${item.suggestedPrice}</li>
                <li>Live sale price: {fmtMoney(livePrice)}</li>
              </ul>
              <div className="price-band">
                <strong>{fmtMoney(livePrice)}</strong>
                <span>{fmtMoney(compareAt)}</span>
                <small>Launch Offer</small>
              </div>
              <div className="product-actions">
                <a href={item.source} target="_blank" rel="noreferrer">
                  Source
                </a>
                <button
                  type="button"
                  onClick={() => {
                    setOpenProduct(item);
                    trackAnalyticsEvent('quick_view_open', {
                      productId: item.id,
                      label: item.name,
                      context: 'catalog-card'
                    });
                  }}
                >
                  Quick View
                </button>
                <a
                  href={createPayPalCheckoutUrl(item, livePrice)}
                  target="_blank"
                  rel="noreferrer"
                  onClick={() => {
                    trackFunnelEvent('checkout_click');
                    trackAnalyticsEvent('product_checkout_click', {
                      productId: item.id,
                      label: item.name,
                      context: 'catalog-card'
                    });
                  }}
                >
                  Buy Instant Access
                </a>
                <button type="button" disabled>
                  Available To Everyone
                </button>
              </div>
            </article>
          );
        })}
      </section>

      <section className="scale-panel" aria-label="Effective product advertisements">
        <h2>Admin Product Ads Studio</h2>
        <p className="small-copy">
          Admin-only ad workspace. Manage campaign copy here while customer purchase pages only show per-product live ad details.
        </p>
        <div className="ad-automation-status">
          <p className="eyebrow">Automated Ad Engine</p>
          <p className="small-copy">
            {Object.keys(autoAdsByProduct).length} products currently have full auto-generated ad bundles.
            New products generate all ads instantly on creation.
          </p>
          <p className="small-copy">Market tone: {activeMarket.label} ({MARKET_AD_TONES[globalMarket] || MARKET_AD_TONES.US})</p>
          {adAutomationLog.length > 0 ? (
            <p className="small-copy">
              Latest automation: {adAutomationLog[0].productName} ({adAutomationLog[0].reason})
            </p>
          ) : null}
        </div>
        <div className="ad-variant-row">
          <span>A/B Ad Variant:</span>
          <button type="button" onClick={() => setAdVariant('A')} className={adVariant === 'A' ? 'active' : ''}>A</button>
          <button type="button" onClick={() => setAdVariant('B')} className={adVariant === 'B' ? 'active' : ''}>B</button>
        </div>
        <div className="bundle-grid">
          {allProducts.map((item) => {
            const adBundle = autoAdsByProduct[item.id];
            const captions = adBundle?.primaryCaptions || buildAdCaptions(item);
            const secondaryCaptions = adBundle?.secondaryCaptions || buildAdCaptions(item);
            const livePrice = getDiscountedPrice(item.suggestedPrice);
            const visual = NICHE_VISUALS[item.niche] || {
              emoji: '⭐',
              angle: 'High-Conversion Product Creative'
            };

            return (
            <article key={`ad-${item.id}`}>
              <div className="ad-creative-card">
                <span>{visual.emoji}</span>
                <div>
                  <p className="eyebrow">{adBundle?.visualBrief || visual.angle}</p>
                  <strong>Irresistible Offer: {fmtMoney(livePrice)}</strong>
                </div>
              </div>
              <h3>{item.name}</h3>
              <p className="ad-headline">
                {adVariant === 'A'
                  ? adBundle?.headlineA || buildAdHeadline(item, adVariant, livePrice)
                  : adBundle?.headlineB || buildAdHeadline(item, adVariant, livePrice)}
              </p>
              {adBundle?.qualityScore ? (
                <p className="ad-quality-chip">Ad Quality Score: {adBundle.qualityScore}/100</p>
              ) : null}
              <p>
                Ad hook: Want real results without wasting time? {item.name} gives a practical step-by-step path and is only
                {' '}
                {fmtMoney(livePrice)}.
              </p>
              <p className="small-copy">Best channels: {AD_CHANNELS.join(' | ')}</p>
              <ul className="ad-caption-list">
                {Object.entries(captions).map(([channel, caption]) => (
                  <li key={`${item.id}-${channel}`}>
                    <strong>{channel}:</strong> {caption}
                  </li>
                ))}
              </ul>
              <details className="ad-secondary-copy">
                <summary>Alternate Auto Captions</summary>
                <ul className="ad-caption-list">
                  {Object.entries(secondaryCaptions).map(([channel, caption]) => (
                    <li key={`${item.id}-${channel}-alt`}>
                      <strong>{channel}:</strong> {caption}
                    </li>
                  ))}
                </ul>
              </details>
              <a
                href={createPayPalCheckoutUrl(item, livePrice)}
                target="_blank"
                rel="noreferrer"
                onClick={() => {
                  trackFunnelEvent('checkout_click');
                  trackAnalyticsEvent('ad_checkout_click', {
                    productId: item.id,
                    label: item.name,
                    context: `ad-variant-${adVariant.toLowerCase()}`
                  });
                }}
              >
                {adBundle?.primaryCTA || 'Promote and Buy Now'}
              </a>
            </article>
          );
          })}
        </div>
      </section>

      <section className="passive-income-section" aria-label="Passive income dashboard" id="passive-income">
        <h2>Passive Income Dashboard - Money While You Sleep 💤💰</h2>
        <p className="eyebrow">Your store generates revenue 24/7 without you lifting a finger</p>

        <div className="revenue-cards-grid">
          <div className="revenue-card primary">
            <p className="label">Total Revenue (All Time)</p>
            <p className="big-number">{fmtMoney(passiveIncomeMetrics.totalRevenue)}</p>
            <p className="small-copy">{passiveIncomeMetrics.salesCount} total sales</p>
          </div>

          <div className="revenue-card">
            <p className="label">Last Sale</p>
            <p className="big-number">{fmtMoney(passiveIncomeMetrics.lastSaleAmount || 0)}</p>
            <p className="small-copy">{passiveIncomeMetrics.lastSaleProduct || 'No sales yet'} at {passiveIncomeMetrics.lastSaleTime || 'N/A'}</p>
          </div>

          <div className="revenue-card">
            <p className="label">Daily Average</p>
            <p className="big-number">{fmtMoney(revenueProjections.dailyAverage)}</p>
            <p className="small-copy">{(revenueProjections.dailyAverage * 365).toFixed(0)} projected annual</p>
          </div>

          <div className="revenue-card secondary">
            <p className="label">This Month Projection</p>
            <p className="big-number">{fmtMoney(revenueProjections.monthlyProjection)}</p>
            <p className="small-copy">Based on current daily average</p>
          </div>
        </div>

        <div className="projections-row">
          <div className="projection-item">
            <p className="label">Weekly Projection</p>
            <p className="projection-value">{fmtMoney(revenueProjections.weeklyProjection)}</p>
          </div>
          <div className="projection-item">
            <p className="label">Annual Projection</p>
            <p className="projection-value">{fmtMoney(revenueProjections.annualProjection)}</p>
          </div>
        </div>

        {topSellingProducts.length > 0 ? (
          <div className="top-products-section">
            <p className="eyebrow">Top Selling Products (Making You Money on Autopilot)</p>
            <div className="top-products-list">
              {topSellingProducts.map((item, idx) => (
                <div key={item.productId} className="top-product-row">
                  <div className="rank">#{idx + 1}</div>
                  <div className="product-info">
                    <p className="product-name">{item.product}</p>
                    <p className="small-copy">{item.saleCount} sales at {fmtMoney(item.avgPrice)} avg</p>
                  </div>
                  <div className="revenue-earned">{fmtMoney(item.revenue)}</div>
                </div>
              ))}
            </div>
          </div>
        ) : null}

        {getPeakHours().length > 0 ? (
          <div className="peak-hours-section">
            <p className="eyebrow">Peak Revenue Hours (When Your Store Prints Money)</p>
            <div className="peak-hours-list">
              {getPeakHours().map((item) => (
                <div key={item.hour} className="peak-hour-row">
                  <p className="hour">{item.hour}</p>
                  <div className="hour-bar" style={{ width: `${(item.revenue / Math.max(...getPeakHours().map((h) => h.revenue), 1)) * 100}%` }}></div>
                  <p className="hour-revenue">{fmtMoney(item.revenue)}</p>
                </div>
              ))}
            </div>
          </div>
        ) : null}

        <div className="notification-setup">
          <p className="eyebrow">🔔 Get Notified on Email & Text Every Time You Make Money</p>
          
          <div className="notification-channel">
            <p className="channel-title">📧 Email Notifications</p>
            <label>
              <input 
                type="email" 
                placeholder="your@email.com" 
                value={notificationEmail} 
                onChange={(e) => setNotificationEmail(e.target.value)} 
              />
            </label>
            <label className="checkbox-label">
              <input 
                type="checkbox" 
                checked={emailNotifications} 
                onChange={(e) => setEmailNotifications(e.target.checked)} 
              />
              Send email notifications
            </label>
            {emailNotifications && notificationEmail ? (
              <p className="status-ok">✅ Emails will be sent to {notificationEmail}</p>
            ) : (
              <p className="status-warning">⚠️ Email notifications disabled or no email set</p>
            )}
          </div>

          <div className="notification-channel">
            <p className="channel-title">📱 Text Message (SMS) Notifications</p>
            <label>
              <input 
                type="tel" 
                placeholder="18764327723" 
                value={notificationPhone} 
                onChange={(e) => setNotificationPhone(e.target.value)} 
              />
            </label>
            <label className="checkbox-label">
              <input 
                type="checkbox" 
                checked={smsNotifications} 
                onChange={(e) => setSmsNotifications(e.target.checked)} 
              />
              Send text message notifications
            </label>
            {smsNotifications && notificationPhone ? (
              <p className="status-ok">✅ Text messages will be sent to {notificationPhone}</p>
            ) : (
              <p className="status-warning">⚠️ Text notifications disabled or no phone set</p>
            )}
          </div>

          <p className="small-copy">You'll get both email AND text message alerts 24/7—so you'll never miss a sale, even if you're sleeping!</p>
          
          {notificationErrors.length > 0 ? (
            <div className="notification-errors">
              <p className="error-title">Recent notification errors:</p>
              <ul>
                {notificationErrors.slice(-3).map((err, idx) => (
                  <li key={idx} className="error-item">{err}</li>
                ))}
              </ul>
            </div>
          ) : null}

          {notificationsSent > 0 ? (
            <p className="notification-success">✅ {notificationsSent} notifications sent successfully</p>
          ) : null}
        </div>

        <button type="button" className="demo-sale-btn" onClick={addSampleSale}>
          📊 Demo: Simulate Sale (to test dashboard)
        </button>

        {salesHistory.length > 0 ? (
          <div className="recent-sales-section">
            <p className="eyebrow">Recent Sales (Last 20)</p>
            <div className="sales-timeline">
              {salesHistory.slice(0, 20).map((sale) => (
                <div key={sale.id} className="sale-item">
                  <div className="sale-time">{new Date(sale.timestamp).toLocaleTimeString()}</div>
                  <div className="sale-product">{allProducts.find((p) => p.id === sale.productId)?.name || 'Unknown'}</div>
                  <div className="sale-amount">+{fmtMoney(sale.amount)}</div>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <div className="empty-state">
            <p className="small-copy">No sales yet. Share your store link to start generating passive income!</p>
          </div>
        )}

        <div className="passive-income-insights">
          <p className="eyebrow">💡 Passive Income Insights</p>
          <div className="insights-grid">
            <div className="insight-card">
              <p className="insight-title">🎯 You're on pace to make:</p>
              <p className="insight-value">{fmtMoney(revenueProjections.annualProjection)}/year</p>
              <p className="small-copy">...without checking your email once</p>
            </div>
            <div className="insight-card">
              <p className="insight-title">📈 Your top earner:</p>
              <p className="insight-value">{topSellingProducts[0]?.product || 'Waiting for first sale'}</p>
              <p className="small-copy">{topSellingProducts[0]?.saleCount > 0 ? `Made ${fmtMoney(topSellingProducts[0].revenue)}` : 'None yet'}</p>
            </div>
            <div className="insight-card">
              <p className="insight-title">⏰ Best time to relax:</p>
              <p className="insight-value">{getPeakHours()[0]?.hour || 'N/A'}</p>
              <p className="small-copy">Your store earns most at this hour</p>
            </div>
          </div>
        </div>
      </section>

      <section className="builder-panel" aria-label="Storefront builder" id="builder">
        <h2>Your Website Builder</h2>
        <div className="ai-demand-lab">
          <p className="eyebrow">AI Demand Lab (Very High Demand Product Insights)</p>
          <p className="small-copy">
            AI tracks what is hot and recommends products with the highest demand potential for {activeMarket.label}.
          </p>
          <div className="ai-demand-grid">
            {aiDemandInsights.map((insight) => (
              <article key={`insight-${insight.niche}`} className="ai-demand-card">
                <p className="eyebrow">{insight.niche}</p>
                <h4>Demand Score {insight.demandScore}/100</h4>
                <p>{insight.trend}</p>
                <p className="small-copy">
                  Recommended: {insight.recommendedProduct.name} ({fmtMoney(insight.recommendedProduct.suggestedPrice)})
                </p>
                <button
                  type="button"
                  className="export-btn"
                  onClick={() => createProductFromAiIdea(insight.recommendedProduct)}
                >
                  AI Create This Product In Store
                </button>
              </article>
            ))}
          </div>
          {aiCreatedStatus ? <p className="small-copy">{aiCreatedStatus}</p> : null}
        </div>

        {customProducts.length > 0 ? (
          <div className="custom-products-list">
            <p className="eyebrow">Your Custom Products</p>
            <div className="custom-products-grid">
              {customProducts.map((product) => (
                <article key={product.id} className="custom-product-item">
                  <h4>{product.name}</h4>
                  <p>{product.description}</p>
                  <p className="small-copy">Price: {fmtMoney(product.suggestedPrice)} | Format: {product.format}</p>
                  <div className="custom-product-actions">
                    <button type="button" onClick={() => startEditProduct(product)}>Edit</button>
                    <button type="button" onClick={() => setDeleteConfirm(product.id)}>Delete</button>
                  </div>
                </article>
              ))}
            </div>
          </div>
        ) : null}

        <div className="add-product-panel">
          <p className="eyebrow">Add More Digital Products</p>
          <div className="builder-grid">
            <label>
              Product name
              <input
                value={newProduct.name}
                onChange={(event) => setNewProduct((prev) => ({ ...prev, name: event.target.value }))}
              />
            </label>

            <label>
              Niche
              <input
                value={newProduct.niche}
                onChange={(event) => setNewProduct((prev) => ({ ...prev, niche: event.target.value }))}
              />
            </label>

            <label>
              Format
              <input
                value={newProduct.format}
                onChange={(event) => setNewProduct((prev) => ({ ...prev, format: event.target.value }))}
              />
            </label>

            <label>
              Price
              <input
                type="number"
                min="1"
                value={newProduct.suggestedPrice}
                onChange={(event) => setNewProduct((prev) => ({ ...prev, suggestedPrice: event.target.value }))}
              />
            </label>

            <label>
              Description
              <input
                value={newProduct.description}
                onChange={(event) => setNewProduct((prev) => ({ ...prev, description: event.target.value }))}
              />
            </label>

            <label>
              Delivery URL
              <input
                value={newProduct.deliveryAsset}
                onChange={(event) => setNewProduct((prev) => ({ ...prev, deliveryAsset: event.target.value }))}
              />
            </label>
          </div>
          <button type="button" className="export-btn" onClick={addCustomProduct}>
            Add Product To Store
          </button>
          <p className="small-copy">New products are listed as PLR and become instantly visible and purchasable.</p>
        </div>

        {editingProduct ? (
          <div className="edit-product-panel">
            <p className="eyebrow">Edit Product</p>
            <div className="builder-grid">
              <label>
                Product name
                <input
                  value={editingProduct.name}
                  onChange={(event) => setEditingProduct((prev) => ({ ...prev, name: event.target.value }))}
                />
              </label>
              <label>
                Niche
                <input
                  value={editingProduct.niche}
                  onChange={(event) => setEditingProduct((prev) => ({ ...prev, niche: event.target.value }))}
                />
              </label>
              <label>
                Format
                <input
                  value={editingProduct.format}
                  onChange={(event) => setEditingProduct((prev) => ({ ...prev, format: event.target.value }))}
                />
              </label>
              <label>
                Price
                <input
                  type="number"
                  min="1"
                  value={editingProduct.suggestedPrice}
                  onChange={(event) => setEditingProduct((prev) => ({ ...prev, suggestedPrice: event.target.value }))}
                />
              </label>
              <label>
                Description
                <input
                  value={editingProduct.description}
                  onChange={(event) => setEditingProduct((prev) => ({ ...prev, description: event.target.value }))}
                />
              </label>
              <label>
                Delivery URL
                <input
                  value={editingProduct.deliveryAsset}
                  onChange={(event) => setEditingProduct((prev) => ({ ...prev, deliveryAsset: event.target.value }))}
                />
              </label>
            </div>
            <div className="edit-actions">
              <button type="button" className="export-btn" onClick={saveEditProduct}>Save Changes</button>
              <button type="button" className="cancel-btn" onClick={() => setEditingProduct(null)}>Cancel</button>
            </div>
          </div>
        ) : null}

        {deleteConfirm ? (
          <div className="delete-confirm-panel">
            <p>Are you sure you want to delete this product? This cannot be undone.</p>
            <div className="delete-actions">
              <button type="button" className="delete-btn" onClick={() => deleteCustomProduct(deleteConfirm)}>Delete</button>
              <button type="button" className="cancel-btn" onClick={() => setDeleteConfirm(null)}>Cancel</button>
            </div>
          </div>
        ) : null}

        <div className="ab-test-panel">
          <p className="eyebrow">A/B Test Your Products, Copy & Prices</p>
          <p className="small-copy">Test different product names, descriptions, prices, and ad copy to see what your customers crave most. Winner variants automatically show best conversion rates.</p>

          {allProducts.length > 0 ? (
            <div className="test-dashboard">
              {allProducts.map((product) => {
                const stats = getTestStats(product.id);
                const winner = getTestWinner(product.id);
                const hasTests = stats && Object.keys(stats).length > 0;

                return (
                  <div key={product.id} className="test-product-card">
                    <h4>{product.name}</h4>

                    {hasTests ? (
                      <div className="test-stats-container">
                        <div className="test-variants-list">
                          {Object.entries(stats).map(([variant, metrics]) => (
                            <div key={variant} className={`test-variant-row ${winner === variant ? 'winner' : ''}`}>
                              <div>
                                <strong>Variant {variant}</strong>
                                <p>Impressions: {metrics.impressions} | Clicks: {metrics.clicks} ({metrics.ctr}%) | Conversions: {metrics.conversions} ({metrics.cvr}%)</p>
                              </div>
                              <button type="button" className={`variant-btn ${activeTestVariants[product.id] === variant ? 'active' : ''}`} onClick={() => setActiveTestVariants((prev) => ({ ...prev, [product.id]: variant }))}>
                                {activeTestVariants[product.id] === variant ? '✓ Active' : 'Activate'}
                              </button>
                              {winner === variant ? <span className="winner-badge">🏆 Winner</span> : null}
                            </div>
                          ))}
                        </div>
                      </div>
                    ) : (
                      <p className="small-copy">No test variants yet. Create one to start testing.</p>
                    )}

                    <div className="test-create-variant">
                      <p className="small-copy">Create variant to test different name, price, or description:</p>
                      <input type="text" placeholder="Variant name (e.g., 'Lower Price', 'Better Description')" id={`variant-name-${product.id}`} />
                      <button type="button" onClick={() => {
                        const input = document.getElementById(`variant-name-${product.id}`);
                        const variantName = input.value.trim();
                        if (variantName) {
                          createProductVariant(product.id, variantName, {
                            name: product.name,
                            suggestedPrice: product.suggestedPrice,
                            description: product.description
                          });
                          input.value = '';
                        }
                      }}>Create & Edit</button>
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <p className="small-copy">No products yet. Add products to start A/B testing.</p>
          )}
        </div>

        <div className="builder-grid">
          <label>
            Store name
            <input value={storeName} onChange={(event) => setStoreName(event.target.value)} />
          </label>

          <label>
            Tagline
            <input value={tagline} onChange={(event) => setTagline(event.target.value)} />
          </label>
        </div>

        <div className="store-preview">
          <h3>{storeName}</h3>
          <p>{tagline}</p>
          <p className="small-copy">
            Live products: {selectedProducts.length}
          </p>
          <div className="hero-cta-row">
            <button type="button" onClick={saveAllPricingChanges}>Save All Prices</button>
            <button type="button" onClick={loadPricingSuggestions} disabled={isLoadingPricingSuggestions}>
              {isLoadingPricingSuggestions ? 'Analyzing...' : 'Get AI Price Suggestions'}
            </button>
            <button type="button" onClick={applySuggestedPricing}>Apply AI Suggestions</button>
          </div>
          {pricingStatus ? <p className="small-copy">{pricingStatus}</p> : null}
          <div className="preview-list">
            {selectedProducts.map((item) => (
              <label key={item.id} className="price-chip">
                <span>{item.name}</span>
                <input
                  type="number"
                  min="1"
                  value={item.listingPrice}
                  onChange={(event) => updateListingPrice(item.id, event.target.value)}
                />
                <button type="button" onClick={() => savePriceUpdate(item.id, item.listingPrice)}>
                  Save Price
                </button>
                <a href={createPayPalCheckoutUrl(item, item.listingPrice)} target="_blank" rel="noreferrer">
                  PayPal checkout link ({fmtMoney(item.listingPrice)})
                </a>
              </label>
            ))}
          </div>
          {pricingSuggestions.length > 0 ? (
            <div className="faq-list">
              {pricingSuggestions.map((item) => {
                const product = allProducts.find((candidate) => candidate.id === item.itemId);
                return (
                  <article key={`pricing-suggestion-${item.itemId}`}>
                    <p>
                      <strong>{product?.name || item.itemId}</strong>
                    </p>
                    <p>
                      Current: {fmtMoney(item.currentPrice)} | Suggested: {fmtMoney(item.suggestedPrice)} | Confidence: {item.confidence}
                    </p>
                    <p>{item.reason}</p>
                  </article>
                );
              })}
            </div>
          ) : null}
        </div>

        <p className="small-copy">
          PayPal receiver: {PAYPAL_BUSINESS_EMAIL}. IPN notifications go to: {API_BASE_URL}/api/paypal/ipn
        </p>

        <button type="button" className="export-btn" onClick={exportStorefrontHtml}>
          Export Storefront HTML
        </button>
      </section>

      <section className="faq-panel" aria-label="Purchase FAQs">
        <h2>Questions Buyers Ask Before Purchasing</h2>
        <div className="faq-list">
          {FAQS.map((item) => {
            const isActive = activeFaq === item.id;
            return (
              <article key={item.id}>
                <button type="button" onClick={() => setActiveFaq(isActive ? '' : item.id)}>
                  {item.question}
                </button>
                {isActive ? <p>{item.answer}</p> : null}
              </article>
            );
          })}
        </div>
      </section>

      <section className="dashboard-panel" aria-label="Owner sales dashboard">
        <h2>Owner Sales Dashboard</h2>
        <p className="small-copy">
          Pull live paid-order metrics from your backend API after PayPal confirmations.
        </p>
        <div className="dashboard-controls">
          <label>
            Admin token
            <input
              value={adminToken}
              onChange={(event) => setAdminToken(event.target.value)}
              placeholder="Set this in backend .env as ADMIN_TOKEN"
            />
          </label>
          <button type="button" onClick={loadMetrics} disabled={isLoadingMetrics}>
            {isLoadingMetrics ? 'Loading...' : 'Refresh Metrics'}
          </button>
          <button type="button" onClick={loadGrowthData}>
            Refresh Growth Data
          </button>
          <button
            type="button"
            onClick={() => {
              if (!metrics) {
                setGrowthMessage('Load metrics before exporting orders CSV.');
                return;
              }

              downloadCsv(
                'orders.csv',
                (metrics.recentOrders || []).map((order) => ({
                  txnId: order.txnId,
                  itemNumber: order.itemNumber,
                  itemName: order.itemName,
                  amount: order.amount,
                  currency: order.currency,
                  payerEmail: order.payerEmail,
                  paidAt: order.paidAt,
                  custom: order.custom
                }))
              );
            }}
          >
            Export Orders CSV
          </button>
          <button
            type="button"
            onClick={() => {
              downloadCsv(
                'leads.csv',
                recentLeads.map((lead) => ({
                  email: lead.email,
                  source: lead.source,
                  createdAt: lead.createdAt
                }))
              );
            }}
          >
            Export Leads CSV
          </button>
          <button
            type="button"
            onClick={() => {
              if (!metrics) {
                setGrowthMessage('Load metrics before exporting affiliate CSV.');
                return;
              }

              downloadCsv(
                'affiliate-performance.csv',
                (metrics.affiliateSummary || []).map((item) => ({
                  code: item.code,
                  clicks: item.clicks,
                  salesCount: item.salesCount,
                  revenue: item.revenue,
                  clickToSaleRate: Number(item.clickToSaleRate || 0).toFixed(2)
                }))
              );
            }}
          >
            Export Affiliate CSV
          </button>
        </div>

        {metricsError ? <p className="error-copy">{metricsError}</p> : null}

        {metrics ? (
          <div className="metrics-grid">
            <article>
              <h3>Total Revenue</h3>
              <p>{fmtMoney(metrics.totalRevenue)}</p>
            </article>
            <article>
              <h3>Paid Orders</h3>
              <p>{metrics.totalOrders}</p>
            </article>
            <article>
              <h3>Average Order Value</h3>
              <p>{fmtMoney(metrics.averageOrderValue)}</p>
            </article>
          </div>
        ) : null}

        <section className="profit-panel" aria-label="Profit goals">
          <h3>Profit Goal Tracker</h3>
          <div className="goal-grid">
            <label>
              Monthly goal
              <input
                type="number"
                value={goalMonthlyRevenue}
                onChange={(event) => setGoalMonthlyRevenue(Number(event.target.value) || 0)}
              />
            </label>
            <label>
              Annual goal
              <input
                type="number"
                value={goalAnnualRevenue}
                onChange={(event) => setGoalAnnualRevenue(Number(event.target.value) || 0)}
              />
            </label>
          </div>
          <div className="progress-stack">
            <p>Monthly progress: {monthlyProgress.toFixed(1)}%</p>
            <div><span style={{ width: `${monthlyProgress}%` }} /></div>
            <p>Annual progress: {annualProgress.toFixed(1)}%</p>
            <div><span style={{ width: `${annualProgress}%` }} /></div>
          </div>
        </section>

        <section className="funnel-panel" aria-label="Funnel tracking">
          <h3>Funnel Tracking</h3>
          <div className="metrics-grid">
            <article>
              <h3>Visits</h3>
              <p>{funnelStats.visits}</p>
            </article>
            <article>
              <h3>Checkout Clicks</h3>
              <p>{funnelStats.checkoutClicks}</p>
            </article>
            <article>
              <h3>Sales</h3>
              <p>{funnelStats.sales}</p>
            </article>
            <article>
              <h3>Visit {'->'} Sale CVR</h3>
              <p>{Number(funnelStats.conversionRate || 0).toFixed(2)}%</p>
            </article>
            <article>
              <h3>Lead Captures</h3>
              <p>{leadCount}</p>
            </article>
          </div>
          {growthMessage ? <p className="small-copy">{growthMessage}</p> : null}
        </section>
      </section>

      <section className="scale-panel" aria-label="Upsells bundles subscriptions">
        <h2>Upsells, Bundles, and Subscriptions</h2>
        <div className="bundle-grid">
          {BUNDLE_OFFERS.map((bundle) => (
            <article key={bundle.id}>
              <h3>{bundle.name}</h3>
              <p>{bundle.includes}</p>
              <strong>{fmtMoney(bundle.price)}</strong>
              <a
                href={createPayPalCheckoutUrl({ id: bundle.id, name: bundle.name, suggestedPrice: bundle.price }, bundle.price)}
                target="_blank"
                rel="noreferrer"
                onClick={() => trackFunnelEvent('checkout_click')}
              >
                Buy Bundle
              </a>
            </article>
          ))}
          <article>
            <h3>Membership Subscription</h3>
            <p>Monthly drops of high-demand templates + automation scripts.</p>
            <strong>{fmtMoney(9)} / month</strong>
            <a
              href={createPayPalSubscriptionUrl({ planName: 'Digital Growth Membership', monthlyPrice: 9 })}
              target="_blank"
              rel="noreferrer"
              onClick={() => trackFunnelEvent('checkout_click')}
            >
              Start Subscription
            </a>
          </article>
        </div>
      </section>

      <section className="scale-panel" aria-label="Email automation sequences">
        <h2>Email Automation Sequences</h2>
        <div className="sequence-grid">
          {EMAIL_SEQUENCES.map((sequence) => (
            <article key={sequence.id}>
              <h3>{sequence.title}</h3>
              <ul>
                {sequence.steps.map((step) => (
                  <li key={step}>{step}</li>
                ))}
              </ul>
            </article>
          ))}
        </div>
        <div className="goal-grid">
          <label>
            Sequence
            <select value={sequenceId} onChange={(event) => setSequenceId(event.target.value)}>
              {EMAIL_SEQUENCES.map((sequence) => (
                <option key={sequence.id} value={sequence.id}>
                  {sequence.title}
                </option>
              ))}
            </select>
          </label>
          <label>
            Recipient email
            <input
              type="email"
              value={sequenceRecipient}
              onChange={(event) => setSequenceRecipient(event.target.value)}
            />
          </label>
          <label>
            First name (optional)
            <input value={sequenceFirstName} onChange={(event) => setSequenceFirstName(event.target.value)} />
          </label>
        </div>
        <button type="button" className="export-btn" onClick={sendSequenceEmail}>
          Send Sequence Email
        </button>
        {sequenceStatus ? <p className="small-copy">{sequenceStatus}</p> : null}
      </section>

      <section className="scale-panel" aria-label="Affiliate system">
        <h2>Affiliate and Referral System</h2>
        <div className="goal-grid">
          <label>
            Affiliate code
            <input value={affiliateCode} onChange={(event) => setAffiliateCode(event.target.value.toUpperCase())} />
          </label>
          <label>
            Your referral store link
            <input value={buildAffiliateStoreLink()} readOnly />
          </label>
        </div>
        <p className="small-copy">
          Share this link with partners. Referral codes are attached to checkout custom fields and appear in
          affiliate summaries from metrics.
        </p>
        {activeRefCode ? <p className="small-copy">Active referral on this session: {activeRefCode}</p> : null}
        {affiliateClickSummary.length ? (
          <div className="metrics-grid">
            {affiliateClickSummary.slice(0, 5).map((item) => (
              <article key={item.code}>
                <h3>{item.code}</h3>
                <p>{item.clicks} clicks</p>
              </article>
            ))}
          </div>
        ) : null}
      </section>

      <section className="scale-panel" aria-label="SEO and social workflow">
        <h2>SEO Content Machine + Social Posting Workflow</h2>
        <label>
          Content niche
          <input value={seoNiche} onChange={(event) => setSeoNiche(event.target.value)} />
        </label>
        <div className="sequence-grid">
          {SEO_WORKFLOWS.map((topic) => (
            <article key={topic}>
              <h3>{topic.replaceAll('[NICHE]', seoNiche)}</h3>
              <p>Repurpose this into: blog post, short video script, carousel, and email teaser.</p>
            </article>
          ))}
        </div>
      </section>

      <section className="platform-panel" aria-label="Cross platform payment automation">
        <h2>Cross-Platform PayPal Automation</h2>
        <p className="small-copy">
          Generate secure PayPal checkout links for Shopify, Gumroad, WordPress, Linktree, social bio links,
          and other platforms so payments land in your PayPal automatically.
        </p>
        <div className="platform-grid">
          <label>
            Platform API key
            <input
              value={platformApiKey}
              onChange={(event) => setPlatformApiKey(event.target.value)}
              placeholder="Set in .env as PLATFORM_API_KEY"
            />
          </label>
          <label>
            Platform name
            <input value={platformName} onChange={(event) => setPlatformName(event.target.value)} />
          </label>
          <label>
            Item name
            <input value={platformItemName} onChange={(event) => setPlatformItemName(event.target.value)} />
          </label>
          <label>
            Item ID
            <input value={platformItemId} onChange={(event) => setPlatformItemId(event.target.value)} />
          </label>
          <label>
            Amount
            <input
              type="number"
              min="1"
              value={platformAmount}
              onChange={(event) => setPlatformAmount(event.target.value)}
            />
          </label>
        </div>
        <button type="button" className="export-btn" onClick={generatePlatformPaymentLink}>
          Generate Platform Payment Link
        </button>
        {platformError ? <p className="error-copy">{platformError}</p> : null}
        {platformPaymentLink ? (
          <p className="small-copy link-wrap">
            Payment link: <a href={platformPaymentLink}>{platformPaymentLink}</a>
          </p>
        ) : null}
      </section>

      {openProduct ? (
        <div className="modal-shell" role="dialog" aria-modal="true" aria-label="Product quick view">
          <article className="modal-card">
            <button type="button" className="modal-close" onClick={() => setOpenProduct(null)}>
              Close
            </button>
            <p className="eyebrow">{openProduct.niche}</p>
            <h2>{openProduct.name}</h2>
            <p>{openProduct.description}</p>
            <ul>
              <li>Format: {openProduct.format}</li>
              <li>Rights: {openProduct.rights}</li>
              <li>Demand score: {getDemandScore(openProduct.demand)}/100</li>
            </ul>
            <a
              className="modal-buy"
              href={createPayPalCheckoutUrl(openProduct, getDiscountedPrice(openProduct.suggestedPrice))}
              target="_blank"
              rel="noreferrer"
              onClick={() => trackFunnelEvent('checkout_click')}
            >
              Buy Instant Access ({fmtMoney(getDiscountedPrice(openProduct.suggestedPrice))})
            </a>
          </article>
        </div>
      ) : null}

      <section className="sticky-checkout" aria-label="Sticky checkout bar">
        <p>
          {selectedProducts.length} products live. Everyone can buy now{activeDiscountPercent > 0 ? ` with ${activeDiscountPercent}% off.` : '.'}
        </p>
        <a
          href={createPayPalCheckoutUrl(featuredProduct, getDiscountedPrice(featuredProduct.suggestedPrice))}
          target="_blank"
          rel="noreferrer"
          onClick={() => trackFunnelEvent('checkout_click')}
        >
          Checkout Featured Offer
        </a>
      </section>
    </main>
  );
}

export default App;
