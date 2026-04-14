import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { format } from 'date-fns';
import {
  MessageSquare, Brain, Database, Lightbulb, Wrench, Eye,
  Send, User, Bot, ChevronRight, CheckCircle, Clock,
  Activity, Zap, Cpu, Server
} from 'lucide-react';

/**
 * AI Agent Frontend - Main Application Component
 *
 * This is the React frontend for the Universal AI Agent Architecture.
 * It provides a user interface for interacting with the AI agent,
 * displaying the agent's reasoning process, and monitoring metrics.
 *
 * Architecture Reference:
 * - Complete flow visualization
 * - Real-time agent state updates
 * - Observability layer display
 */

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

// Initialize session ID
const generateSessionId = () => {
  return `session_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
};

function App() {
  // State management
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState(generateSessionId());
  const [isConnected, setIsConnected] = useState(false);
  const [health, setHealth] = useState(null);
  const [currentTrace, setCurrentTrace] = useState([]);
  const [toolResults, setToolResults] = useState([]);
  const [metrics, setMetrics] = useState({
    totalRequests: 0,
    successfulRequests: 0,
    avgLatency: 0,
    totalCost: 0
  });
  const [activeFlowStep, setActiveFlowStep] = useState(null);

  const messagesEndRef = useRef(null);

  // Scroll to bottom of messages
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Check health on mount
  useEffect(() => {
    checkHealth();
  }, []);

  /**
   * Check API health status
   */
  const checkHealth = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/api/health`);
      setHealth(response.data);
      setIsConnected(true);
    } catch (error) {
      console.error('Health check failed:', error);
      setIsConnected(false);
    }
  };

  /**
   * Send message to the AI Agent
   *
   * This function sends a message through the complete agent pipeline:
   * 1. Safety checks (Guardrails)
   * 2. Perception Layer
   * 3. Memory System
   * 4. Reasoning Engine
   * 5. Planning Module
   * 6. Tool Execution Layer
   * 7. Final response
   */
  const sendMessage = async () => {
    if (!inputMessage.trim() || isLoading) return;

    const userMessage = {
      role: 'user',
      content: inputMessage,
      timestamp: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setIsLoading(true);

    // Set active flow step to show processing
    setActiveFlowStep('perception');

    try {
      // Call the API
      const response = await axios.post(`${API_BASE_URL}/api/chat`, {
        message: inputMessage,
        session_id: sessionId,
        user_id: 'web_user'
      });

      const data = response.data;

      // Update flow visualization
      setActiveFlowStep('reasoning');

      // Simulate flow through components
      setTimeout(() => setActiveFlowStep('planning'), 500);
      setTimeout(() => setActiveFlowStep('tools'), 1000);
      setTimeout(() => setActiveFlowStep('output'), 1500);

      // Add assistant response
      const assistantMessage = {
        role: 'assistant',
        content: data.output,
        timestamp: new Date().toISOString(),
        reasoningTrace: data.reasoning_trace || [],
        toolResults: data.tool_results || []
      };

      setMessages(prev => [...prev, assistantMessage]);

      // Update trace display
      setCurrentTrace(data.reasoning_trace || []);

      // Update tool results
      setToolResults(data.tool_results || []);

      // Update metrics
      if (data.metrics) {
        setMetrics(prev => ({
          ...prev,
          totalRequests: prev.totalRequests + 1,
          successfulRequests: data.success ? prev.successfulRequests + 1 : prev.successfulRequests
        }));
      }

      // Clear active flow step
      setTimeout(() => setActiveFlowStep(null), 2000);

    } catch (error) {
      console.error('Error sending message:', error);

      const errorMessage = {
        role: 'assistant',
        content: 'I apologize, but I encountered an error processing your request. Please try again.',
        timestamp: new Date().toISOString(),
        isError: true
      };

      setMessages(prev => [...prev, errorMessage]);
      setActiveFlowStep(null);
    } finally {
      setIsLoading(false);
    }
  };

  /**
   * Handle key press (Enter to send)
   */
  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  /**
   * Reset conversation
   */
  const resetConversation = () => {
    setMessages([]);
    setSessionId(generateSessionId());
    setCurrentTrace([]);
    setToolResults([]);
    setActiveFlowStep(null);
  };

  return (
    <div className="app-container">
      {/* Header */}
      <header className="app-header">
        <h1>
          <Brain size={24} style={{ marginRight: '8px', verticalAlign: 'middle' }} />
          AI Agent Interface
        </h1>
        <div className="header-badge">
          <span className={`status-indicator ${isConnected ? '' : 'disconnected'}`}
                style={{ background: isConnected ? '#4CAF50' : '#f44336' }}></span>
          <span>{isConnected ? 'Connected' : 'Disconnected'}</span>
        </div>
      </header>

      {/* Main Content */}
      <main className="main-content">
        {/* Chat Panel */}
        <section className="chat-panel">
          <div className="chat-header">
            <h2>
              <MessageSquare size={16} style={{ marginRight: '8px', verticalAlign: 'middle' }} />
              Conversation
            </h2>
          </div>

          <div className="chat-messages">
            {messages.length === 0 ? (
              <div className="empty-state">
                <div className="empty-state-icon">
                  <Bot size={64} />
                </div>
                <p>Start a conversation with the AI Agent</p>
                <p style={{ fontSize: '0.875rem', marginTop: '8px' }}>
                  The agent will process your message through multiple layers:
                  Perception, Memory, Reasoning, Planning, and Tool Execution.
                </p>
              </div>
            ) : (
              messages.map((msg, index) => (
                <div key={index} className="message">
                  <div className={`message-avatar ${msg.role}`}>
                    {msg.role === 'user' ? <User size={18} /> : <Bot size={18} />}
                  </div>
                  <div className="message-content">
                    <p>{msg.content}</p>
                    {msg.reasoningTrace && msg.reasoningTrace.length > 0 && (
                      <details style={{ marginTop: '8px' }}>
                        <summary style={{ cursor: 'pointer', color: '#AABFFF', fontSize: '0.875rem' }}>
                          View Reasoning Trace
                        </summary>
                        <div style={{ marginTop: '8px' }}>
                          {msg.reasoningTrace.map((step, i) => (
                            <div key={i} style={{
                              padding: '4px 8px',
                              background: '#0f0f1a',
                              borderRadius: '4px',
                              marginBottom: '4px',
                              fontSize: '0.75rem'
                            }}>
                              <strong>Step {step.step}:</strong> {step.thought}
                              {step.action && <span style={{ color: '#2E7D2E' }}> → {step.action}</span>}
                            </div>
                          ))}
                        </div>
                      </details>
                    )}
                    <div className="timestamp">
                      {format(new Date(msg.timestamp), 'HH:mm:ss')}
                    </div>
                  </div>
                </div>
              ))
            )}
            {isLoading && (
              <div className="loading">
                <div className="loading-spinner"></div>
                <span>Agent is processing...</span>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input Area */}
          <div className="input-area">
            <div className="input-container">
              <textarea
                className="message-input"
                value={inputMessage}
                onChange={(e) => setInputMessage(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="Type your message here..."
                rows={1}
                disabled={isLoading}
              />
              <button
                className="send-button"
                onClick={sendMessage}
                disabled={isLoading || !inputMessage.trim()}
              >
                <Send size={18} />
              </button>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: '8px' }}>
              <button
                onClick={resetConversation}
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: '#888',
                  cursor: 'pointer',
                  fontSize: '0.75rem'
                }}
              >
                Reset Conversation
              </button>
              <span style={{ color: '#666', fontSize: '0.75rem' }}>
                Session: {sessionId.slice(0, 12)}...
              </span>
            </div>
          </div>
        </section>

        {/* Sidebar */}
        <aside className="sidebar">
          {/* Architecture Flow */}
          <div className="architecture-panel">
            <h3>
              <Zap size={14} style={{ marginRight: '4px', verticalAlign: 'middle' }} />
              Agent Architecture Flow
            </h3>
            <div className="architecture-flow">
              <div className={`flow-step ${activeFlowStep === 'perception' ? 'active' : ''}`}>
                <div className="flow-step-icon perception">1</div>
                <span>Perception Layer</span>
                <span className="flow-arrow">→</span>
              </div>
              <div className={`flow-step ${activeFlowStep === 'memory' ? 'active' : ''}`}>
                <div className="flow-step-icon memory">2</div>
                <span>Memory System</span>
                <span className="flow-arrow">→</span>
              </div>
              <div className={`flow-step ${activeFlowStep === 'reasoning' ? 'active' : ''}`}>
                <div className="flow-step-icon reasoning">3</div>
                <span>Reasoning Engine</span>
                <span className="flow-arrow">→</span>
              </div>
              <div className={`flow-step ${activeFlowStep === 'planning' ? 'active' : ''}`}>
                <div className="flow-step-icon planning">4</div>
                <span>Planning Module</span>
                <span className="flow-arrow">→</span>
              </div>
              <div className={`flow-step ${activeFlowStep === 'tools' ? 'active' : ''}`}>
                <div className="flow-step-icon tools">5</div>
                <span>Tool Execution</span>
                <span className="flow-arrow">→</span>
              </div>
              <div className={`flow-step ${activeFlowStep === 'output' ? 'active completed' : ''}`}>
                <div className="flow-step-icon output">6</div>
                <span>Output</span>
                {activeFlowStep === 'output' && <CheckCircle size={14} style={{ marginLeft: 'auto', color: '#4CAF50' }} />}
              </div>
            </div>
          </div>

          {/* Metrics Panel */}
          <div className="metrics-panel">
            <h3>
              <Activity size={14} style={{ marginRight: '4px', verticalAlign: 'middle' }} />
              Observability Metrics
            </h3>
            <div className="metrics-grid">
              <div className="metric-card">
                <div className="metric-value">{messages.length}</div>
                <div className="metric-label">Messages</div>
              </div>
              <div className="metric-card">
                <div className="metric-value">{currentTrace.length}</div>
                <div className="metric-label">Reasoning Steps</div>
              </div>
              <div className="metric-card">
                <div className="metric-value">{toolResults.length}</div>
                <div className="metric-label">Tool Calls</div>
              </div>
              <div className="metric-card">
                <div className="metric-value">{metrics.successfulRequests}</div>
                <div className="metric-label">Successful</div>
              </div>
            </div>
          </div>

          {/* Reasoning Trace Panel */}
          <div className="trace-panel">
            <h3>
              <Lightbulb size={14} style={{ marginRight: '4px', verticalAlign: 'middle' }} />
              Reasoning Trace
            </h3>
            <div className="trace-list">
              {currentTrace.length === 0 ? (
                <div style={{ color: '#666', textAlign: 'center', padding: '16px' }}>
                  No reasoning trace yet
                </div>
              ) : (
                currentTrace.map((step, index) => (
                  <div key={index} className="trace-item">
                    <div className="trace-step">Step {step.step}</div>
                    <div className="trace-thought">{step.thought}</div>
                    {step.action && (
                      <div className="trace-action">
                        Action: {step.action}
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Tool Results Panel */}
          <div className="tools-panel">
            <h3>
              <Wrench size={14} style={{ marginRight: '4px', verticalAlign: 'middle' }} />
              Tool Execution
            </h3>
            {toolResults.length === 0 ? (
              <div style={{ color: '#666', textAlign: 'center', padding: '16px' }}>
                No tool executions yet
              </div>
            ) : (
              toolResults.map((result, index) => (
                <div key={index} className="tool-result">
                  <div className={`tool-name ${result.success ? 'tool-success' : 'tool-error'}`}>
                    {result.tool_name}
                    {result.success ? (
                      <CheckCircle size={12} style={{ marginLeft: '4px' }} />
                    ) : (
                      <span style={{ color: '#f44336', marginLeft: '4px' }}>✗</span>
                    )}
                  </div>
                  <div style={{ fontSize: '0.75rem', color: '#888' }}>
                    {result.result || result.error}
                  </div>
                </div>
              ))
            )}
          </div>
        </aside>
      </main>
    </div>
  );
}

export default App;
