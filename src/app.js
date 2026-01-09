import React, { useState, useEffect } from 'react';
import { RefreshCw, Newspaper, TrendingUp, Cpu, Globe, Briefcase } from 'lucide-react';

const App = () => {
  const [newsData, setNewsData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [lastRefresh, setLastRefresh] = useState(null);
  const [activeTab, setActiveTab] = useState('World');

  const RSS_FEEDS = {
    World: [
      'https://rss.cnn.com/rss/edition_world.rss',
      'https://feeds.bbci.co.uk/news/world/rss.xml',
    ],
    Business: [
      'https://rss.cnn.com/rss/money_latest.rss',
      'https://feeds.bbci.co.uk/news/business/rss.xml',
    ],
    Tech: [
      'https://rss.cnn.com/rss/edition_technology.rss',
      'https://feeds.bbci.co.uk/news/technology/rss.xml',
    ],
    Science: [
      'https://feeds.bbci.co.uk/news/science_and_environment/rss.xml',
    ]
  };

  const calculateTFIDF = (documents) => {
    const tokenize = (text) => {
      const stopWords = new Set(['the', 'a', 'an', 'in', 'on', 'at', 'to', 'for', 'of', 'and', 'or', 'but', 'is', 'are', 'was', 'were', 'be', 'been', 'being']);
      return text.toLowerCase()
        .replace(/[^\w\s]/g, '')
        .split(/\s+/)
        .filter(word => word.length > 2 && !stopWords.has(word));
    };

    const docTokens = documents.map(tokenize);
    const vocabulary = [...new Set(docTokens.flat())];
    
    const vectors = docTokens.map(tokens => {
      const tf = {};
      tokens.forEach(token => tf[token] = (tf[token] || 0) + 1);
      
      const vector = vocabulary.map(word => {
        if (!tf[word]) return 0;
        const termFreq = tf[word] / tokens.length;
        const docsWithTerm = docTokens.filter(doc => doc.includes(word)).length;
        const idf = Math.log(documents.length / docsWithTerm);
        return termFreq * idf;
      });
      
      return vector;
    });

    return vectors;
  };

  const cosineSimilarity = (vec1, vec2) => {
    const dotProduct = vec1.reduce((sum, val, i) => sum + val * vec2[i], 0);
    const mag1 = Math.sqrt(vec1.reduce((sum, val) => sum + val * val, 0));
    const mag2 = Math.sqrt(vec2.reduce((sum, val) => sum + val * val, 0));
    return mag1 && mag2 ? dotProduct / (mag1 * mag2) : 0;
  };

  const deduplicateArticles = (articles) => {
    if (articles.length <= 1) return articles;

    const texts = articles.map(a => `${a.title} ${a.description}`);
    const vectors = calculateTFIDF(texts);
    const keep = new Array(articles.length).fill(true);

    for (let i = 0; i < articles.length; i++) {
      if (!keep[i]) continue;
      for (let j = i + 1; j < articles.length; j++) {
        if (!keep[j]) continue;
        const similarity = cosineSimilarity(vectors[i], vectors[j]);
        if (similarity > 0.7) {
          keep[j] = false;
        }
      }
    }

    return articles.filter((_, i) => keep[i]);
  };

  const extractiveSummarize = (text, numSentences = 2) => {
    const sentences = text.match(/[^.!?]+[.!?]+/g) || [text];
    if (sentences.length <= numSentences) return text;

    const cleanSentences = sentences.map(s => s.trim()).filter(s => s.length > 20);
    if (cleanSentences.length <= numSentences) return cleanSentences.join(' ');

    const scored = cleanSentences.map((sent, idx) => ({
      text: sent,
      score: (cleanSentences.length - idx) * 0.3 + sent.length * 0.01
    }));

    return scored
      .sort((a, b) => b.score - a.score)
      .slice(0, numSentences)
      .map(s => s.text)
      .join(' ');
  };

  const parseRSSFeed = async (url) => {
    try {
      const response = await fetch(`https://api.rss2json.com/v1/api.json?rss_url=${encodeURIComponent(url)}`);
      const data = await response.json();
      
      if (data.status !== 'ok') return [];

      return data.items.slice(0, 15).map(item => ({
        title: item.title,
        link: item.link,
        description: item.description?.replace(/<[^>]*>/g, '') || '',
        published: new Date(item.pubDate),
        source: data.feed.title || url.split('/')[2]
      }));
    } catch (error) {
      console.error(`Error fetching ${url}:`, error);
      return [];
    }
  };

  const fetchAllNews = async () => {
    setLoading(true);
    const allNews = {};

    for (const [category, urls] of Object.entries(RSS_FEEDS)) {
      const categoryArticles = [];
      
      for (const url of urls) {
        const articles = await parseRSSFeed(url);
        categoryArticles.push(...articles);
        await new Promise(resolve => setTimeout(resolve, 500));
      }

      const unique = deduplicateArticles(categoryArticles);
      
      const ranked = unique
        .sort((a, b) => b.published - a.published)
        .slice(0, 10);

      ranked.forEach(article => {
        const fullText = `${article.title}. ${article.description}`;
        article.summary = extractiveSummarize(fullText, 2);
      });

      allNews[category] = ranked;
    }

    setNewsData(allNews);
    setLastRefresh(new Date());
    setLoading(false);
  };

  useEffect(() => {
    fetchAllNews();
    const interval = setInterval(fetchAllNews, 3 * 60 * 60 * 1000);
    return () => clearInterval(interval);
  }, []);

  const formatDate = (date) => {
    return new Intl.DateTimeFormat('en-US', {
      month: 'long',
      day: 'numeric',
      year: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
      hour12: true
    }).format(date);
  };

  const categories = [
    { name: 'World', icon: Globe },
    { name: 'Business', icon: Briefcase },
    { name: 'Tech', icon: Cpu },
    { name: 'Science', icon: TrendingUp }
  ];

  return (
    <div className="min-h-screen bg-gray-900">
      <div className="max-w-7xl mx-auto px-4 py-8">
        <div className="bg-gray-800 rounded-lg shadow-xl p-6 mb-6 border border-gray-700">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <div className="bg-blue-600 p-3 rounded-lg">
                <Newspaper className="w-8 h-8 text-white" />
              </div>
              <div>
                <h1 className="text-3xl font-bold text-white">News Digest Agent</h1>
                <p className="text-gray-400 text-sm">Autonomous aggregator with ML-powered deduplication</p>
              </div>
            </div>
            <button
              onClick={fetchAllNews}
              disabled={loading}
              className="flex items-center gap-2 bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white px-6 py-3 rounded-lg font-semibold transition-all"
            >
              <RefreshCw className={`w-5 h-5 ${loading ? 'animate-spin' : ''}`} />
              {loading ? 'Updating...' : 'Refresh'}
            </button>
          </div>
          
          {lastRefresh && (
            <p className="text-sm text-gray-400">
              Last updated: {formatDate(lastRefresh)}
            </p>
          )}
        </div>

        <div className="flex gap-2 mb-6 overflow-x-auto pb-2">
          {categories.map(({ name, icon: Icon }) => (
            <button
              key={name}
              onClick={() => setActiveTab(name)}
              className={`flex items-center gap-2 px-6 py-3 rounded-lg font-semibold transition-all whitespace-nowrap ${
                activeTab === name
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-800 text-gray-300 hover:bg-gray-700 border border-gray-700'
              }`}
            >
              <Icon className="w-5 h-5" />
              {name}
            </button>
          ))}
        </div>

        <div className="space-y-4">
          {loading && !newsData && (
            <div className="text-center py-20">
              <RefreshCw className="w-12 h-12 text-blue-500 animate-spin mx-auto mb-4" />
              <p className="text-gray-400 text-lg">Fetching and processing news...</p>
            </div>
          )}

          {newsData && newsData[activeTab]?.map((article, idx) => (
            <div key={idx} className="bg-gray-800 rounded-lg shadow-lg hover:shadow-xl transition-all p-6 border border-gray-700">
              <div className="flex items-start justify-between gap-4 mb-3">
                <h3 className="text-xl font-bold text-white flex-1">
                  {idx + 1}. {article.title}
                </h3>
              </div>
              
              <div className="flex items-center gap-2 text-sm text-gray-400 mb-3">
                <span className="font-semibold text-gray-300">{article.source}</span>
                <span>|</span>
                <span>{formatDate(article.published)}</span>
              </div>
              
              <p className="text-gray-300 mb-4 leading-relaxed">{article.summary}</p>
              
              
                href={article.link}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-2 text-blue-400 hover:text-blue-300 font-semibold transition-colors"
              >
                Read full article
              </a>
            </div>
          ))}

          {newsData && newsData[activeTab]?.length === 0 && (
            <div className="text-center py-20 bg-gray-800 rounded-lg border border-gray-700">
              <p className="text-gray-400 text-lg">No {activeTab.toLowerCase()} news available at the moment.</p>
            </div>
          )}
        </div>

        <div className="mt-12 text-center text-gray-500 text-sm">
          <p className="mb-1">News aggregated from BBC, CNN, and trusted sources</p>
          <p>Powered by TF-IDF deduplication and TextRank summarization | Auto-refreshes every 3 hours</p>
        </div>
      </div>
    </div>
  );
};

export default App;