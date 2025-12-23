from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
from typing import List, Dict
from datetime import datetime
import re
import networkx as nx

class NewsProcessor:
    def __init__(self, similarity_threshold: float = 0.7):
        self.similarity_threshold = similarity_threshold
        self.vectorizer = TfidfVectorizer(stop_words='english', max_features=5000)
    
    def clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        text = re.sub(r'<[^>]+>', '', text)  # Remove HTML tags
        text = re.sub(r'\s+', ' ', text)  # Normalize whitespace
        return text.strip()
    
    def deduplicate_articles(self, articles: List[Dict]) -> List[Dict]:
        """Remove duplicate or very similar articles"""
        if len(articles) <= 1:
            return articles
        
        # Combine title and description for similarity comparison
        texts = [self.clean_text(f"{a['title']} {a['description']}") for a in articles]
        
        try:
            tfidf_matrix = self.vectorizer.fit_transform(texts)
            similarity_matrix = cosine_similarity(tfidf_matrix)
            
            # Keep track of which articles to keep
            keep = [True] * len(articles)
            
            for i in range(len(articles)):
                if not keep[i]:
                    continue
                for j in range(i + 1, len(articles)):
                    if not keep[j]:
                        continue
                    if similarity_matrix[i][j] > self.similarity_threshold:
                        # Keep the one with more recent date
                        if articles[i]['published'] >= articles[j]['published']:
                            keep[j] = False
                        else:
                            keep[i] = False
                            break
            
            return [a for i, a in enumerate(articles) if keep[i]]
        except:
            return articles
    
    def rank_articles(self, articles: List[Dict]) -> List[Dict]:
        """Rank articles by recency and source diversity"""
        if not articles:
            return []
        
        now = datetime.now()
        
        # Calculate recency score (newer = higher)
        for article in articles:
            hours_old = (now - article['published']).total_seconds() / 3600
            article['recency_score'] = max(0, 100 - hours_old)
        
        # Sort by recency
        articles.sort(key=lambda x: x['recency_score'], reverse=True)
        
        return articles
    
    def extractive_summarize(self, text: str, num_sentences: int = 2) -> str:
        """Summarize text using TextRank extractive method"""
        text = self.clean_text(text)
        
        # Split into sentences
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 20]
        
        if len(sentences) <= num_sentences:
            return ' '.join(sentences) + '.'
        
        try:
            # Create TF-IDF matrix
            vectorizer = TfidfVectorizer(stop_words='english')
            tfidf_matrix = vectorizer.fit_transform(sentences)
            
            # Calculate similarity matrix
            similarity_matrix = cosine_similarity(tfidf_matrix)
            
            # Create graph and calculate PageRank
            nx_graph = nx.from_numpy_array(similarity_matrix)
            scores = nx.pagerank(nx_graph)
            
            # Get top sentences
            ranked_sentences = sorted(((scores[i], s) for i, s in enumerate(sentences)), reverse=True)
            
            # Return top sentences in original order
            top_indices = sorted([sentences.index(s) for _, s in ranked_sentences[:num_sentences]])
            summary = ' '.join([sentences[i] for i in top_indices]) + '.'
            
            return summary
        except:
            # Fallback to first sentences
            return ' '.join(sentences[:num_sentences]) + '.'
    
    def process_category(self, articles: List[Dict], top_n: int = 10) -> List[Dict]:
        """Process articles for a category: deduplicate, rank, summarize"""
        # Deduplicate
        unique_articles = self.deduplicate_articles(articles)
        
        # Rank
        ranked_articles = self.rank_articles(unique_articles)
        
        # Take top N
        top_articles = ranked_articles[:top_n]
        
        # Summarize
        for article in top_articles:
            full_text = f"{article['title']}. {article['description']}"
            article['summary'] = self.extractive_summarize(full_text, num_sentences=2)
        
        return top_articles