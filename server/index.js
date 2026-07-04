import cors from 'cors';
import dotenv from 'dotenv';
import express from 'express';
import fs from 'node:fs';
import fsPromises from 'node:fs/promises';
import path from 'node:path';
import nodemailer from 'nodemailer';
import { DELIVERY_PRODUCTS } from './catalog.js';

dotenv.config();

const app = express();
const PORT = Number(process.env.PORT || process.env.API_PORT || 8787);
const PAYPAL_MODE = process.env.PAYPAL_MODE || 'live';
const PAYPAL_BUSINESS_EMAIL = process.env.PAYPAL_BUSINESS_EMAIL || 'ajones60155@gmail.com';
const ADMIN_TOKEN = process.env.ADMIN_TOKEN || 'change-me-now';
const ADMIN_OWNER_NAME = process.env.ADMIN_OWNER_NAME || 'Anthony Jones';
const PLATFORM_API_KEY = process.env.PLATFORM_API_KEY || 'change-platform-key';
const OWNER_RESELL_COMMISSION_RATE = Math.min(
  100,
  Math.max(0, Number.parseFloat(process.env.OWNER_RESELL_COMMISSION_RATE || '20') || 20)
);
const DATA_DIR = path.resolve(process.env.DATA_DIR || 'server/runtime-data');
const SEED_DATA_DIR = path.resolve('server/data');
const ORDERS_PATH = path.join(DATA_DIR, 'orders.json');
const FUNNEL_PATH = path.join(DATA_DIR, 'funnel.json');
const LEADS_PATH = path.join(DATA_DIR, 'leads.json');
const AFFILIATE_CLICKS_PATH = path.join(DATA_DIR, 'affiliate_clicks.json');
const PRICING_PATH = path.join(DATA_DIR, 'pricing.json');
const ENGAGEMENT_PATH = path.join(DATA_DIR, 'engagement.json');
const DIST_PATH = path.resolve('dist');

const DEFAULT_PRICES = {
  'reels-hook-pack': 9,
  'canva-story-pack': 11,
  'notion-daily-planner': 12,
  'resume-cover-bundle': 9,
  'budget-sheet-pack': 8,
  'thumbnail-asset-vault': 10,
  'podcast-audio-pack': 7,
  'belly-fat-reset-blueprint': 11
};

const paypalVerifyUrl =
  PAYPAL_MODE === 'sandbox'
    ? 'https://ipnpb.sandbox.paypal.com/cgi-bin/webscr'
    : 'https://ipnpb.paypal.com/cgi-bin/webscr';

const defaultDataFiles = {
  'orders.json': [],
  'funnel.json': {
    visits: 0,
    checkoutClicks: 0,
    sales: 0,
    updatedAt: ''
  },
  'leads.json': [],
  'affiliate_clicks.json': [],
  'pricing.json': {
    prices: { ...DEFAULT_PRICES },
    updatedAt: ''
  },
  'engagement.json': {
    eventCounts: {},
    productCounts: {},
    recentEvents: [],
    updatedAt: ''
  }
};

const pathExists = async (targetPath) => {
  try {
    await fsPromises.access(targetPath);
    return true;
  } catch {
    return false;
  }
};

const writeJsonFile = async (targetPath, data) => {
  await fsPromises.writeFile(targetPath, `${JSON.stringify(data, null, 2)}\n`, 'utf8');
};

const ensureRuntimeDataFiles = async () => {
  await fsPromises.mkdir(DATA_DIR, { recursive: true });

  for (const [fileName, fallbackValue] of Object.entries(defaultDataFiles)) {
    const runtimePath = path.join(DATA_DIR, fileName);
    if (await pathExists(runtimePath)) {
      continue;
    }

    const seedPath = path.join(SEED_DATA_DIR, fileName);
    if (await pathExists(seedPath)) {
      await fsPromises.copyFile(seedPath, runtimePath);
      continue;
    }

    await writeJsonFile(runtimePath, fallbackValue);
  }
};

app.use(cors());
app.use(express.json());

const readOrders = async () => {
  try {
    const raw = await fsPromises.readFile(ORDERS_PATH, 'utf8');
    return JSON.parse(raw);
  } catch {
    return [];
  }
};

const writeOrders = async (orders) => {
  await fsPromises.writeFile(ORDERS_PATH, `${JSON.stringify(orders, null, 2)}\n`, 'utf8');
};

const readFunnel = async () => {
  try {
    const raw = await fsPromises.readFile(FUNNEL_PATH, 'utf8');
    return JSON.parse(raw);
  } catch {
    return {
      visits: 0,
      checkoutClicks: 0,
      sales: 0,
      updatedAt: ''
    };
  }
};

const writeFunnel = async (funnel) => {
  await fsPromises.writeFile(FUNNEL_PATH, `${JSON.stringify(funnel, null, 2)}\n`, 'utf8');
};

const readLeads = async () => {
  try {
    const raw = await fsPromises.readFile(LEADS_PATH, 'utf8');
    return JSON.parse(raw);
  } catch {
    return [];
  }
};

const writeLeads = async (leads) => {
  await fsPromises.writeFile(LEADS_PATH, `${JSON.stringify(leads, null, 2)}\n`, 'utf8');
};

const readAffiliateClicks = async () => {
  try {
    const raw = await fsPromises.readFile(AFFILIATE_CLICKS_PATH, 'utf8');
    return JSON.parse(raw);
  } catch {
    return [];
  }
};

const writeAffiliateClicks = async (clicks) => {
  await fsPromises.writeFile(AFFILIATE_CLICKS_PATH, `${JSON.stringify(clicks, null, 2)}\n`, 'utf8');
};

const normalizePrice = (value, fallback = 9) => {
  const parsed = Number.parseFloat(value);
  if (!Number.isFinite(parsed) || parsed <= 0) {
    return Number(fallback);
  }

  return Number(parsed.toFixed(2));
};

const readPricing = async () => {
  try {
    const raw = await fsPromises.readFile(PRICING_PATH, 'utf8');
    const parsed = JSON.parse(raw);
    if (!parsed || typeof parsed !== 'object' || !parsed.prices || typeof parsed.prices !== 'object') {
      return { prices: { ...DEFAULT_PRICES }, updatedAt: '' };
    }

    const normalizedPrices = { ...DEFAULT_PRICES };
    Object.entries(parsed.prices).forEach(([itemId, value]) => {
      normalizedPrices[itemId] = normalizePrice(value, normalizedPrices[itemId] || 9);
    });

    return {
      prices: normalizedPrices,
      updatedAt: parsed.updatedAt || ''
    };
  } catch {
    return { prices: { ...DEFAULT_PRICES }, updatedAt: '' };
  }
};

const writePricing = async (pricing) => {
  await fsPromises.writeFile(PRICING_PATH, `${JSON.stringify(pricing, null, 2)}\n`, 'utf8');
};

const readEngagement = async () => {
  try {
    const raw = await fsPromises.readFile(ENGAGEMENT_PATH, 'utf8');
    const parsed = JSON.parse(raw);

    return {
      eventCounts: parsed?.eventCounts && typeof parsed.eventCounts === 'object' ? parsed.eventCounts : {},
      productCounts: parsed?.productCounts && typeof parsed.productCounts === 'object' ? parsed.productCounts : {},
      recentEvents: Array.isArray(parsed?.recentEvents) ? parsed.recentEvents : [],
      updatedAt: parsed?.updatedAt || ''
    };
  } catch {
    return {
      eventCounts: {},
      productCounts: {},
      recentEvents: [],
      updatedAt: ''
    };
  }
};

const writeEngagement = async (engagement) => {
  await fsPromises.writeFile(ENGAGEMENT_PATH, `${JSON.stringify(engagement, null, 2)}\n`, 'utf8');
};

const getDownloadUrl = (itemNumber) => {
  if (DELIVERY_PRODUCTS[itemNumber]) {
    return DELIVERY_PRODUCTS[itemNumber].downloadUrl;
  }

  return process.env.DEFAULT_DOWNLOAD_URL || 'https://example.com/downloads/default-bundle.zip';
};

const getTransporter = () => {
  if (!process.env.SMTP_HOST || !process.env.SMTP_USER || !process.env.SMTP_PASS) {
    return null;
  }

  return nodemailer.createTransport({
    host: process.env.SMTP_HOST,
    port: Number(process.env.SMTP_PORT || 587),
    secure: process.env.SMTP_SECURE === 'true',
    auth: {
      user: process.env.SMTP_USER,
      pass: process.env.SMTP_PASS
    }
  });
};

const sendDeliveryEmail = async (order) => {
  const transporter = getTransporter();

  if (!transporter) {
    return { sent: false, reason: 'SMTP not configured' };
  }

  if (!order.payerEmail) {
    return { sent: false, reason: 'No buyer email in payment payload' };
  }

  const buyerMessage = {
    from: process.env.SMTP_FROM || process.env.SMTP_USER,
    to: order.payerEmail,
    subject: `Your digital product: ${order.itemName}`,
    text: `Thanks for your purchase!\n\nOrder ID: ${order.txnId}\nProduct: ${order.itemName}\nAmount: ${order.currency} ${order.amount}\nDownload: ${order.downloadUrl}\n\nNeed help? Reply to this email.`
  };

  const sellerMessage = {
    from: process.env.SMTP_FROM || process.env.SMTP_USER,
    to: PAYPAL_BUSINESS_EMAIL,
    subject: `New paid order: ${order.itemName}`,
    text: `A new order was paid.\n\nOrder ID: ${order.txnId}\nBuyer: ${order.payerEmail || 'unknown'}\nProduct: ${order.itemName}\nAmount: ${order.currency} ${order.amount}`
  };

  await transporter.sendMail(buyerMessage);
  await transporter.sendMail(sellerMessage);

  return { sent: true };
};

const parseExpectedAmountFromCustom = (customValue) => {
  if (!customValue) {
    return null;
  }

  const parts = String(customValue)
    .split('|')
    .map((part) => part.trim())
    .filter(Boolean);

  for (let idx = parts.length - 1; idx >= 0; idx -= 1) {
    const parsed = Number.parseFloat(parts[idx]);
    if (Number.isFinite(parsed) && parsed > 0) {
      return parsed;
    }
  }

  return null;
};

const parseRefCodeFromCustom = (customValue) => {
  if (!customValue) {
    return '';
  }

  const match = String(customValue).match(/(?:^|[|&])ref=([a-zA-Z0-9_-]+)/i);
  return match ? match[1].trim().toUpperCase() : '';
};

const calcOwnerResellCommission = (amount, resellerCode) => {
  if (!resellerCode) {
    return 0;
  }

  return Number((toMoney(amount) * (OWNER_RESELL_COMMISSION_RATE / 100)).toFixed(2));
};

const sendOwnerIntegrityAlert = async ({ subject, details }) => {
  const transporter = getTransporter();

  if (!transporter) {
    console.warn('[PAYMENT INTEGRITY ALERT]', subject, details);
    return { sent: false, reason: 'SMTP not configured' };
  }

  await transporter.sendMail({
    from: process.env.SMTP_FROM || process.env.SMTP_USER,
    to: PAYPAL_BUSINESS_EMAIL,
    subject,
    text: details
  });

  return { sent: true };
};

const buildSequenceEmail = ({ sequenceId, toEmail, firstName }) => {
  const safeName = firstName?.trim() || 'there';
  const intro = `Hi ${safeName},`;

  if (sequenceId === 'cart-recovery') {
    return {
      subject: 'Still thinking it over? Your digital toolkit is waiting',
      text: `${intro}\n\nYou were close to grabbing your digital toolkit. Here is your direct checkout link so you can finish in one click.\n\nIf you have any questions, reply and we will help right away.\n\n- Digital Market Team`
    };
  }

  if (sequenceId === 'buyer-ascension') {
    return {
      subject: 'Unlock your next-level bundle',
      text: `${intro}\n\nThanks for being part of our marketplace. Based on your interest, we put together an advanced bundle and monthly membership option for faster results.\n\nReply with your niche and we will recommend the best offer.\n\n- Digital Market Team`
    };
  }

  return {
    subject: 'Welcome to your digital growth system',
    text: `${intro}\n\nWelcome in. Your starter kit is ready and this week you will get simple steps to launch your first profitable digital product.\n\nKeep this email and watch for the next tip.\n\n- Digital Market Team`
  };
};

const validateIpnPayload = async (rawPayload) => {
  const verificationBody = `cmd=_notify-validate&${rawPayload}`;
  const response = await fetch(paypalVerifyUrl, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/x-www-form-urlencoded',
      Connection: 'close'
    },
    body: verificationBody
  });

  return response.text();
};

const toMoney = (value) => Number.parseFloat(value || '0') || 0;

const buildPricingSuggestions = ({ prices, orders, funnel }) => {
  const visits = Number(funnel?.visits || 0);
  const sales = Number(funnel?.sales || 0);
  const conversionRate = visits > 0 ? (sales / visits) * 100 : 0;

  const orderStats = orders.reduce((acc, order) => {
    const key = order.itemNumber;
    if (!key) {
      return acc;
    }

    if (!acc[key]) {
      acc[key] = {
        salesCount: 0,
        revenue: 0
      };
    }

    acc[key].salesCount += 1;
    acc[key].revenue += toMoney(order.amount);
    return acc;
  }, {});

  return Object.entries(prices).map(([itemId, currentPrice]) => {
    const stat = orderStats[itemId] || { salesCount: 0, revenue: 0 };
    const salesCount = stat.salesCount;
    const avgPaid = salesCount > 0 ? stat.revenue / salesCount : 0;
    let multiplier = 1;
    let reason = 'Price is stable with current demand signals.';
    let confidence = 'medium';

    if (salesCount >= 5 && conversionRate >= 2.5) {
      multiplier = 1.1;
      reason = 'Strong sales volume with healthy conversion. Test a moderate increase.';
      confidence = 'high';
    } else if (salesCount >= 2 && conversionRate < 1.5) {
      multiplier = 0.93;
      reason = 'Some sales but overall conversion is low. Test a slight price drop to improve checkout rate.';
      confidence = 'medium';
    } else if (salesCount === 0 && visits >= 25) {
      multiplier = 0.85;
      reason = 'Traffic is present without conversions. Lowering price can reduce purchase friction.';
      confidence = 'high';
    } else if (salesCount === 1 && visits >= 20) {
      multiplier = 0.95;
      reason = 'Early traction with low conversion. A small discount may unlock more first buyers.';
      confidence = 'medium';
    }

    if (avgPaid > 0 && avgPaid > currentPrice * 1.05) {
      multiplier = Math.max(multiplier, 1.08);
      reason = 'Buyers already accept a higher paid average. You can likely raise base price safely.';
      confidence = 'high';
    }

    const suggestedPrice = normalizePrice(currentPrice * multiplier, currentPrice);
    const expectedLift =
      suggestedPrice < currentPrice
        ? 'Expected conversion lift from lower purchase friction.'
        : suggestedPrice > currentPrice
          ? 'Expected revenue lift with stable demand.'
          : 'Maintain current price while collecting more data.';

    return {
      itemId,
      currentPrice: normalizePrice(currentPrice),
      suggestedPrice,
      salesCount,
      avgPaid: normalizePrice(avgPaid, 0),
      conversionRate: Number(conversionRate.toFixed(2)),
      confidence,
      reason,
      expectedLift
    };
  });
};

const buildPayPalCheckoutUrl = ({
  itemName,
  itemNumber,
  amount,
  currency,
  notifyUrl,
  returnUrl,
  cancelUrl,
  custom
}) => {
  const safeAmount = toMoney(amount);
  const params = new URLSearchParams({
    cmd: '_xclick',
    business: PAYPAL_BUSINESS_EMAIL,
    item_name: itemName,
    item_number: itemNumber,
    amount: safeAmount.toFixed(2),
    currency_code: currency || 'USD',
    no_shipping: '1'
  });

  if (notifyUrl) {
    params.set('notify_url', notifyUrl);
  }

  if (returnUrl) {
    params.set('return', returnUrl);
  }

  if (cancelUrl) {
    params.set('cancel_return', cancelUrl);
  }

  if (custom) {
    params.set('custom', custom);
  }

  return `https://www.paypal.com/cgi-bin/webscr?${params.toString()}`;
};

const platformGuard = (req, res, next) => {
  const key = req.headers['x-platform-key'] || req.query.key;

  if (!key || key !== PLATFORM_API_KEY) {
    res.status(401).json({ ok: false, error: 'Invalid platform API key' });
    return;
  }

  next();
};

app.get('/api/health', (_req, res) => {
  res.json({ ok: true, paypalMode: PAYPAL_MODE });
});

app.post('/api/funnel/event', async (req, res) => {
  const { eventType } = req.body || {};

  if (!eventType) {
    res.status(400).json({ ok: false, error: 'eventType is required' });
    return;
  }

  const funnel = await readFunnel();

  if (eventType === 'visit') {
    funnel.visits += 1;
  }

  if (eventType === 'checkout_click') {
    funnel.checkoutClicks += 1;
  }

  if (eventType === 'sale') {
    funnel.sales += 1;
  }

  funnel.updatedAt = new Date().toISOString();
  await writeFunnel(funnel);

  res.json({ ok: true, funnel });
});

app.post('/api/analytics/event', async (req, res) => {
  const { eventType = '', productId = '', label = '', page = '/', context = '' } = req.body || {};
  const normalizedEventType = String(eventType).trim().toLowerCase();

  if (!normalizedEventType) {
    res.status(400).json({ ok: false, error: 'eventType is required' });
    return;
  }

  const engagement = await readEngagement();
  engagement.eventCounts[normalizedEventType] = (engagement.eventCounts[normalizedEventType] || 0) + 1;

  const normalizedProductId = String(productId).trim();
  if (normalizedProductId) {
    engagement.productCounts[normalizedProductId] = (engagement.productCounts[normalizedProductId] || 0) + 1;
  }

  engagement.recentEvents = [
    {
      eventType: normalizedEventType,
      productId: normalizedProductId,
      label: String(label).trim(),
      page: String(page).trim() || '/',
      context: String(context).trim(),
      createdAt: new Date().toISOString()
    },
    ...engagement.recentEvents
  ].slice(0, 100);
  engagement.updatedAt = new Date().toISOString();

  await writeEngagement(engagement);
  res.json({ ok: true });
});

app.get('/api/analytics/summary', async (_req, res) => {
  const engagement = await readEngagement();
  const topEvents = Object.entries(engagement.eventCounts)
    .map(([eventType, count]) => ({ eventType, count }))
    .sort((a, b) => b.count - a.count)
    .slice(0, 6);
  const topProducts = Object.entries(engagement.productCounts)
    .map(([productId, count]) => ({ productId, count }))
    .sort((a, b) => b.count - a.count)
    .slice(0, 4);

  res.json({
    ok: true,
    updatedAt: engagement.updatedAt,
    pageViews: engagement.eventCounts.page_view || 0,
    checkoutClicks: engagement.eventCounts.product_checkout_click || 0,
    quickViews: engagement.eventCounts.quick_view_open || 0,
    leadCaptures: engagement.eventCounts.lead_capture || 0,
    topEvents,
    topProducts
  });
});

app.post('/api/leads', async (req, res) => {
  const { email = '', source = 'website' } = req.body || {};

  if (!email || !email.includes('@')) {
    res.status(400).json({ ok: false, error: 'A valid email is required' });
    return;
  }

  const leads = await readLeads();
  const normalized = email.trim().toLowerCase();

  if (leads.some((lead) => lead.email === normalized)) {
    res.json({ ok: true, duplicate: true });
    return;
  }

  const lead = {
    email: normalized,
    source,
    createdAt: new Date().toISOString()
  };

  await writeLeads([lead, ...leads]);
  res.json({ ok: true, leadSaved: true });
});

app.post('/api/affiliate/click', async (req, res) => {
  const { code = '', page = '/', source = 'direct' } = req.body || {};
  const normalized = code.trim().toUpperCase();

  if (!normalized) {
    res.status(400).json({ ok: false, error: 'Affiliate code is required' });
    return;
  }

  const clicks = await readAffiliateClicks();
  const click = {
    code: normalized,
    page,
    source,
    createdAt: new Date().toISOString()
  };

  await writeAffiliateClicks([click, ...clicks].slice(0, 10000));
  res.json({ ok: true, clickSaved: true });
});

app.post('/api/payments/platform-link', platformGuard, (req, res) => {
  const {
    platform = 'external-platform',
    itemName,
    itemNumber,
    amount,
    currency = 'USD',
    returnUrl,
    cancelUrl,
    notifyUrl,
    refCode = ''
  } = req.body || {};

  if (!itemName || !itemNumber || !amount) {
    res.status(400).json({ ok: false, error: 'itemName, itemNumber, and amount are required' });
    return;
  }

  const normalizedRefCode = String(refCode).trim().toUpperCase();
  const custom = normalizedRefCode
    ? `${platform}|${itemNumber}|${toMoney(amount).toFixed(2)}|ref=${normalizedRefCode}`
    : `${platform}|${itemNumber}|${toMoney(amount).toFixed(2)}`;
  const paypalUrl = buildPayPalCheckoutUrl({
    itemName,
    itemNumber,
    amount,
    currency,
    notifyUrl,
    returnUrl,
    cancelUrl,
    custom
  });

  res.json({
    ok: true,
    platform,
    refCode: normalizedRefCode,
    paypalUrl,
    htmlButton: `<a href="${paypalUrl}" target="_blank" rel="noreferrer noopener">Pay with PayPal</a>`,
    markdownLink: `[Pay with PayPal](${paypalUrl})`
  });
});

app.post('/api/paypal/ipn', express.text({ type: 'application/x-www-form-urlencoded' }), async (req, res) => {
  const rawPayload = req.body || '';
  const ipnData = new URLSearchParams(rawPayload);

  try {
    const verificationResult = await validateIpnPayload(rawPayload);

    if (verificationResult !== 'VERIFIED') {
      res.status(400).json({ ok: false, reason: 'IPN verification failed' });
      return;
    }

    const paymentStatus = ipnData.get('payment_status');
    const receiverEmail = (ipnData.get('receiver_email') || '').toLowerCase();
    const businessEmail = (ipnData.get('business') || '').toLowerCase();
    const expectedReceiver = PAYPAL_BUSINESS_EMAIL.toLowerCase();

    if (paymentStatus !== 'Completed') {
      res.status(202).json({ ok: true, skipped: true, reason: 'Payment not completed' });
      return;
    }

    if (receiverEmail !== expectedReceiver || (businessEmail && businessEmail !== expectedReceiver)) {
      await sendOwnerIntegrityAlert({
        subject: 'Payment integrity alert: receiver mismatch',
        details: `A payment notification did not match your PayPal account.\n\nExpected: ${expectedReceiver}\nreceiver_email: ${receiverEmail || 'missing'}\nbusiness: ${businessEmail || 'missing'}\nraw: ${rawPayload}`
      });

      res.status(202).json({ ok: true, skipped: true, reason: 'Receiver account mismatch' });
      return;
    }

    const txnId = ipnData.get('txn_id');
    const itemNumber = ipnData.get('item_number') || 'unknown-item';
    const itemName = ipnData.get('item_name') || DELIVERY_PRODUCTS[itemNumber]?.name || 'Digital product';
    const grossAmount = toMoney(ipnData.get('mc_gross'));
    const customValue = ipnData.get('custom') || '';
    const expectedAmount = parseExpectedAmountFromCustom(customValue);
    const amountMismatch = Number.isFinite(expectedAmount) && Math.abs(grossAmount - expectedAmount) > 0.01;
    const orders = await readOrders();
    const resellerCode = parseRefCodeFromCustom(customValue);
    const ownerCommissionAmount = calcOwnerResellCommission(grossAmount, resellerCode);

    if (orders.some((order) => order.txnId === txnId)) {
      res.json({ ok: true, duplicate: true });
      return;
    }

    const order = {
      txnId,
      itemNumber,
      itemName,
      amount: grossAmount,
      currency: ipnData.get('mc_currency') || 'USD',
      payerEmail: ipnData.get('payer_email') || '',
      payerFirstName: ipnData.get('first_name') || '',
      payerLastName: ipnData.get('last_name') || '',
      paidAt: ipnData.get('payment_date') || new Date().toISOString(),
      custom: customValue,
      resellerCode,
      ownerCommissionRate: OWNER_RESELL_COMMISSION_RATE,
      ownerCommissionAmount,
      downloadUrl: getDownloadUrl(itemNumber),
      status: amountMismatch ? 'paid_flagged' : 'paid'
    };

    await writeOrders([order, ...orders]);

    if (amountMismatch) {
      await sendOwnerIntegrityAlert({
        subject: `Payment integrity alert: amount mismatch on ${itemName}`,
        details: `Transaction ${txnId} has an amount mismatch.\n\nExpected from custom payload: ${expectedAmount?.toFixed(2)}\nReceived mc_gross: ${grossAmount.toFixed(2)}\nCurrency: ${order.currency}\nBuyer: ${order.payerEmail || 'unknown'}\nItem: ${itemName}`
      });
    }

    const funnel = await readFunnel();
    funnel.sales += 1;
    funnel.updatedAt = new Date().toISOString();
    await writeFunnel(funnel);

    const mailResult = await sendDeliveryEmail(order);

    res.json({ ok: true, orderSaved: true, emailSent: mailResult.sent });
  } catch (error) {
    res.status(500).json({ ok: false, error: error.message });
  }
});

// Email notification endpoint
app.post('/api/notifications/email', async (req, res) => {
  try {
    const { to, subject, productName, amount, timestamp, storeName } = req.body;

    if (!to || !productName || !amount) {
      return res.status(400).json({ ok: false, error: 'Missing required fields' });
    }

    const transporter = getTransporter();

    if (!transporter) {
      // SMTP not configured - just log it for now
      console.log(`📧 [NOTIFICATION] Email would be sent to ${to}:`);
      console.log(`   Subject: ${subject}`);
      console.log(`   Product: ${productName}`);
      console.log(`   Amount: ${amount}`);
      console.log(`   Timestamp: ${timestamp}`);
      return res.json({ ok: true, sent: false, reason: 'SMTP not configured', logged: true });
    }

    const emailContent = {
      from: process.env.SMTP_FROM || process.env.SMTP_USER,
      to,
      subject,
      html: `
        <div style="font-family: Arial, sans-serif; max-width: 500px; margin: 0 auto;">
          <div style="background: linear-gradient(135deg, #ff5c3d, #ffa366); color: white; padding: 20px; border-radius: 8px 8px 0 0;">
            <h2 style="margin: 0;">💰 New Sale!</h2>
          </div>
          <div style="background: #f9f9f9; padding: 20px; border-radius: 0 0 8px 8px;">
            <p><strong>${storeName}</strong> just made a sale!</p>
            <p style="font-size: 18px; color: #ff5c3d;"><strong>${productName}</strong></p>
            <p style="font-size: 24px; font-weight: bold; color: #10233d; margin: 10px 0;">${amount}</p>
            <p style="color: #666; margin: 0;">Sold on: ${timestamp}</p>
            <p style="margin-top: 20px; padding-top: 20px; border-top: 1px solid #ddd; color: #666; font-size: 12px;">
              Your store is generating passive income 24/7!
            </p>
          </div>
        </div>
      `,
      text: `New Sale!\n\n${storeName} just sold ${productName} for ${amount}\n\nTimestamp: ${timestamp}\n\nYour store is making money while you sleep!`
    };

    await transporter.sendMail(emailContent);
    res.json({ ok: true, sent: true });
  } catch (error) {
    console.error('Email notification error:', error);
    res.status(500).json({ ok: false, error: error.message });
  }
});

// SMS notification endpoint
app.post('/api/notifications/sms', async (req, res) => {
  try {
    const { to, productName, amount, timestamp, storeName } = req.body;

    if (!to || !productName || !amount) {
      return res.status(400).json({ ok: false, error: 'Missing required fields' });
    }

    // Log for now - Twilio integration can be added by setting env vars
    console.log(`📱 [SMS NOTIFICATION] Message would be sent to ${to}:`);
    console.log(`   ${storeName} Sale Alert: ${productName} sold for ${amount} at ${timestamp}`);

    if (process.env.TWILIO_ACCOUNT_SID && process.env.TWILIO_AUTH_TOKEN && process.env.TWILIO_PHONE) {
      // Twilio integration (optional)
      try {
        const twilio = require('twilio');
        const client = twilio(process.env.TWILIO_ACCOUNT_SID, process.env.TWILIO_AUTH_TOKEN);
        
        await client.messages.create({
          body: `💰 ${storeName} Sale Alert!\n${productName} sold for ${amount}\nTime: ${timestamp}`,
          from: process.env.TWILIO_PHONE,
          to
        });

        return res.json({ ok: true, sent: true, method: 'twilio' });
      } catch (twilioError) {
        console.error('Twilio SMS error:', twilioError);
      }
    }

    // Return success even if not configured - can be integrated later
    res.json({ ok: true, sent: false, reason: 'SMS not yet configured', logged: true });
  } catch (error) {
    console.error('SMS notification error:', error);
    res.status(500).json({ ok: false, error: error.message });
  }
});

const adminGuard = (req, res, next) => {
  const token = req.query.token || req.headers['x-admin-token'];

  if (!token || token !== ADMIN_TOKEN) {
    res.status(401).json({ ok: false, error: 'Unauthorized' });
    return;
  }

  next();
};

app.get('/api/admin/auth/check', adminGuard, async (_req, res) => {
  res.json({ ok: true, adminOwner: ADMIN_OWNER_NAME });
});

app.post('/api/ads/push', adminGuard, async (req, res) => {
  try {
    const { storeName, campaigns } = req.body || {};

    if (!Array.isArray(campaigns) || campaigns.length === 0) {
      res.status(400).json({ ok: false, error: 'campaigns array is required' });
      return;
    }

    const normalized = campaigns.map((campaign) => ({
      productId: campaign.id || campaign.productId || 'unknown',
      productName: campaign.productName || 'Unknown product',
      targetAudience: campaign.targetAudience || 'General digital buyers',
      primaryCopy: campaign.primaryCopy || '',
      landingUrl: campaign.landingUrl || '',
      platformCount: Array.isArray(campaign.platforms) ? campaign.platforms.length : 0,
      platforms: Array.isArray(campaign.platforms) ? campaign.platforms : [],
      pushedAt: new Date().toISOString(),
      storeName: storeName || 'Digital Store'
    }));

    normalized.forEach((campaign) => {
      console.log('[AI AD PUSH]', {
        storeName: campaign.storeName,
        product: campaign.productName,
        audience: campaign.targetAudience,
        platforms: campaign.platforms,
        link: campaign.landingUrl
      });
    });

    res.json({
      ok: true,
      pushed: true,
      campaigns: normalized
    });
  } catch (error) {
    res.status(500).json({ ok: false, error: error.message });
  }
});

app.get('/api/admin/orders', adminGuard, async (_req, res) => {
  const orders = await readOrders();
  res.json({ ok: true, orders });
});

app.get('/api/admin/funnel', adminGuard, async (_req, res) => {
  const funnel = await readFunnel();
  const conversionRate = funnel.visits > 0 ? (funnel.sales / funnel.visits) * 100 : 0;
  const checkoutRate = funnel.visits > 0 ? (funnel.checkoutClicks / funnel.visits) * 100 : 0;

  res.json({
    ok: true,
    ...funnel,
    conversionRate,
    checkoutRate
  });
});

app.get('/api/admin/leads', adminGuard, async (_req, res) => {
  const leads = await readLeads();
  res.json({
    ok: true,
    totalLeads: leads.length,
    recentLeads: leads.slice(0, 25)
  });
});

app.get('/api/admin/affiliate-clicks', adminGuard, async (_req, res) => {
  const clicks = await readAffiliateClicks();

  const byCode = clicks.reduce((acc, item) => {
    if (!acc[item.code]) {
      acc[item.code] = {
        code: item.code,
        clicks: 0
      };
    }

    acc[item.code].clicks += 1;
    return acc;
  }, {});

  res.json({
    ok: true,
    totalClicks: clicks.length,
    summary: Object.values(byCode).sort((a, b) => b.clicks - a.clicks),
    recentClicks: clicks.slice(0, 25)
  });
});

app.get('/api/admin/reseller-commissions', adminGuard, async (_req, res) => {
  const orders = await readOrders();
  const resellerOrders = orders.filter((order) => {
    if (order.resellerCode) {
      return true;
    }

    return Boolean(parseRefCodeFromCustom(order.custom || ''));
  });

  const summaryMap = resellerOrders.reduce((acc, order) => {
    const code = order.resellerCode || parseRefCodeFromCustom(order.custom || '');
    if (!code) {
      return acc;
    }

    if (!acc[code]) {
      acc[code] = {
        code,
        salesCount: 0,
        revenue: 0,
        ownerCommissionDue: 0
      };
    }

    acc[code].salesCount += 1;
    acc[code].revenue += toMoney(order.amount);
    acc[code].ownerCommissionDue +=
      Number.isFinite(Number(order.ownerCommissionAmount)) && Number(order.ownerCommissionAmount) > 0
        ? Number(order.ownerCommissionAmount)
        : calcOwnerResellCommission(order.amount, code);
    return acc;
  }, {});

  const byReseller = Object.values(summaryMap)
    .map((item) => ({
      ...item,
      revenue: Number(item.revenue.toFixed(2)),
      ownerCommissionDue: Number(item.ownerCommissionDue.toFixed(2))
    }))
    .sort((a, b) => b.ownerCommissionDue - a.ownerCommissionDue);

  const totalResellerSalesRevenue = byReseller.reduce((sum, item) => sum + item.revenue, 0);
  const totalOwnerCommissionDue = byReseller.reduce((sum, item) => sum + item.ownerCommissionDue, 0);

  res.json({
    ok: true,
    ownerCommissionRatePercent: OWNER_RESELL_COMMISSION_RATE,
    totalResellerSalesRevenue: Number(totalResellerSalesRevenue.toFixed(2)),
    totalOwnerCommissionDue: Number(totalOwnerCommissionDue.toFixed(2)),
    byReseller,
    recentResellerOrders: resellerOrders.slice(0, 25)
  });
});

app.get('/api/admin/engagement', adminGuard, async (_req, res) => {
  const engagement = await readEngagement();
  const topEvents = Object.entries(engagement.eventCounts)
    .map(([eventType, count]) => ({ eventType, count }))
    .sort((a, b) => b.count - a.count);
  const topProducts = Object.entries(engagement.productCounts)
    .map(([productId, count]) => ({ productId, count }))
    .sort((a, b) => b.count - a.count);

  res.json({
    ok: true,
    updatedAt: engagement.updatedAt,
    topEvents,
    topProducts,
    recentEvents: engagement.recentEvents.slice(0, 25)
  });
});

app.post('/api/email/sequence/send', adminGuard, async (req, res) => {
  const { toEmail = '', sequenceId = 'welcome-sequence', firstName = '' } = req.body || {};

  if (!toEmail || !toEmail.includes('@')) {
    res.status(400).json({ ok: false, error: 'Valid recipient email is required' });
    return;
  }

  const transporter = getTransporter();

  if (!transporter) {
    res.status(400).json({ ok: false, error: 'SMTP is not configured' });
    return;
  }

  const email = buildSequenceEmail({ sequenceId, toEmail, firstName });

  await transporter.sendMail({
    from: process.env.SMTP_FROM || process.env.SMTP_USER,
    to: toEmail.trim().toLowerCase(),
    subject: email.subject,
    text: email.text
  });

  res.json({ ok: true, sent: true, sequenceId });
});

app.get('/api/pricing', async (_req, res) => {
  const pricing = await readPricing();
  res.json({ ok: true, ...pricing });
});

app.get('/api/admin/pricing', adminGuard, async (_req, res) => {
  const pricing = await readPricing();
  res.json({ ok: true, ...pricing });
});

app.post('/api/admin/pricing', adminGuard, async (req, res) => {
  const { itemId = '', price } = req.body || {};
  const normalizedItemId = String(itemId).trim();

  if (!normalizedItemId) {
    res.status(400).json({ ok: false, error: 'itemId is required' });
    return;
  }

  const nextPrice = normalizePrice(price, NaN);
  if (!Number.isFinite(nextPrice) || nextPrice <= 0) {
    res.status(400).json({ ok: false, error: 'price must be a number greater than 0' });
    return;
  }

  const pricing = await readPricing();
  pricing.prices[normalizedItemId] = nextPrice;
  pricing.updatedAt = new Date().toISOString();
  await writePricing(pricing);

  res.json({ ok: true, ...pricing, itemId: normalizedItemId, price: nextPrice });
});

app.post('/api/admin/pricing/suggestions', adminGuard, async (_req, res) => {
  const [pricing, orders, funnel] = await Promise.all([readPricing(), readOrders(), readFunnel()]);
  const suggestions = buildPricingSuggestions({ prices: pricing.prices, orders, funnel });

  res.json({
    ok: true,
    generatedAt: new Date().toISOString(),
    funnel: {
      visits: funnel.visits || 0,
      sales: funnel.sales || 0,
      conversionRate: Number(((funnel.visits || 0) > 0 ? ((funnel.sales || 0) / funnel.visits) * 100 : 0).toFixed(2))
    },
    suggestions
  });
});

app.post('/api/admin/pricing/apply-suggestions', adminGuard, async (req, res) => {
  const { minConfidence = 'medium' } = req.body || {};
  const confidenceRank = { low: 1, medium: 2, high: 3 };
  const threshold = confidenceRank[minConfidence] || confidenceRank.medium;

  const [pricing, orders, funnel] = await Promise.all([readPricing(), readOrders(), readFunnel()]);
  const suggestions = buildPricingSuggestions({ prices: pricing.prices, orders, funnel });

  const applied = [];
  suggestions.forEach((item) => {
    if ((confidenceRank[item.confidence] || 0) < threshold) {
      return;
    }

    if (item.suggestedPrice !== item.currentPrice) {
      pricing.prices[item.itemId] = item.suggestedPrice;
      applied.push({
        itemId: item.itemId,
        oldPrice: item.currentPrice,
        newPrice: item.suggestedPrice,
        confidence: item.confidence
      });
    }
  });

  pricing.updatedAt = new Date().toISOString();
  await writePricing(pricing);

  res.json({ ok: true, appliedCount: applied.length, applied, pricing });
});

app.get('/api/admin/metrics', adminGuard, async (_req, res) => {
  const orders = await readOrders();
  const affiliateClicks = await readAffiliateClicks();
  const totalRevenue = orders.reduce((sum, order) => sum + toMoney(order.amount), 0);
  const totalOrders = orders.length;
  const averageOrderValue = totalOrders > 0 ? totalRevenue / totalOrders : 0;

  const topProductsMap = orders.reduce((acc, order) => {
    const key = order.itemNumber;

    if (!acc[key]) {
      acc[key] = {
        itemNumber: key,
        itemName: order.itemName,
        salesCount: 0,
        revenue: 0
      };
    }

    acc[key].salesCount += 1;
    acc[key].revenue += toMoney(order.amount);
    return acc;
  }, {});

  const topProducts = Object.values(topProductsMap)
    .sort((a, b) => b.revenue - a.revenue)
    .slice(0, 5);

  const affiliateMap = orders.reduce((acc, order) => {
    const code = order.resellerCode || parseRefCodeFromCustom(order.custom || '');

    if (!code) {
      return acc;
    }

    if (!acc[code]) {
      acc[code] = {
        code,
        salesCount: 0,
        revenue: 0,
        ownerCommissionDue: 0
      };
    }

    acc[code].salesCount += 1;
    acc[code].revenue += toMoney(order.amount);
    acc[code].ownerCommissionDue +=
      Number.isFinite(Number(order.ownerCommissionAmount)) && Number(order.ownerCommissionAmount) > 0
        ? Number(order.ownerCommissionAmount)
        : calcOwnerResellCommission(order.amount, code);
    return acc;
  }, {});

  const clickMap = affiliateClicks.reduce((acc, click) => {
    const code = click.code || '';

    if (!code) {
      return acc;
    }

    acc[code] = (acc[code] || 0) + 1;
    return acc;
  }, {});

  const affiliateSummary = Object.values(affiliateMap)
    .map((item) => {
      const clicks = clickMap[item.code] || 0;
      return {
        ...item,
        clicks,
        ownerCommissionDue: Number(item.ownerCommissionDue.toFixed(2)),
        clickToSaleRate: clicks > 0 ? (item.salesCount / clicks) * 100 : 0
      };
    })
    .sort((a, b) => b.revenue - a.revenue);

  const totalOwnerCommissionDue = affiliateSummary.reduce(
    (sum, item) => sum + Number(item.ownerCommissionDue || 0),
    0
  );

  res.json({
    ok: true,
    totalRevenue,
    totalOrders,
    averageOrderValue,
    ownerCommissionRatePercent: OWNER_RESELL_COMMISSION_RATE,
    totalOwnerCommissionDue: Number(totalOwnerCommissionDue.toFixed(2)),
    topProducts,
    recentOrders: orders.slice(0, 10),
    affiliateSummary,
    totalAffiliateClicks: affiliateClicks.length
  });
});

if (fs.existsSync(DIST_PATH)) {
  app.use(express.static(DIST_PATH));

  app.get(/^(?!\/api).*/, (_req, res) => {
    res.sendFile(path.join(DIST_PATH, 'index.html'));
  });
}

const startServer = async () => {
  await ensureRuntimeDataFiles();

  app.listen(PORT, () => {
    console.log(`API listening on http://localhost:${PORT}`);
    console.log(`PayPal IPN mode: ${PAYPAL_MODE}`);
    console.log(`Runtime data dir: ${DATA_DIR}`);
  });
};

startServer().catch((error) => {
  console.error('Failed to initialize server runtime data files:', error);
  process.exit(1);
});
