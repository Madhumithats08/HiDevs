import React, { useState, useEffect } from 'react';
import { 
  LayoutGrid, MessageSquare, Send, 
  AlertTriangle, Plus, Sparkles, RotateCw, 
  User, Calendar, X, Check, FilePlus2,
  Search, Bell, Settings, LogOut, Eye, MoreVertical,
  Clock, CheckCircle2, CheckSquare, Home, ClipboardList, HelpCircle, ChevronDown, AlertCircle
} from 'lucide-react';

// Custom Markdown Renderer for assistant focus suggestions
const renderMarkdown = (text) => {
  if (!text) return null;
  return text.split('\n').map((line, idx) => {
    let isBullet = line.trim().startsWith('- ') || line.trim().startsWith('* ');
    let cleanLine = line.replace(/^[\s-*]+\s*/, '');
    
    let parts = cleanLine.split('**');
    let renderedParts = parts.map((part, pIdx) => {
      if (pIdx % 2 === 1) return <strong key={pIdx} className="text-blue-600 font-semibold">{part}</strong>;
      return part;
    });

    if (line.trim().startsWith('###')) {
      return <h4 key={idx} className="text-xs font-bold text-slate-800 mt-2 mb-1 uppercase tracking-wider text-blue-600">{line.replace('###', '').trim()}</h4>;
    } else if (line.trim().startsWith('##')) {
      return <h3 key={idx} className="text-sm font-bold text-slate-700 mt-3 mb-1.5">{line.replace('##', '').trim()}</h3>;
    } else if (line.trim().startsWith('#')) {
      return <h2 key={idx} className="text-base font-extrabold text-slate-900 mt-4 mb-2">{line.replace('#', '').trim()}</h2>;
    }

    if (isBullet) {
      return (
        <div key={idx} className="flex items-start space-x-2 my-1 text-xs text-slate-650">
          <span className="text-blue-500 mt-1">•</span>
          <span>{renderedParts}</span>
        </div>
      );
    }
    return <p key={idx} className="text-xs text-slate-650 my-1 leading-relaxed">{renderedParts}</p>;
  });
};

// Helper component to render initials avatar
const UserAvatar = ({ name, size = "w-8 h-8" }) => {
  if (!name) return (
    <div className={`${size} rounded-full bg-slate-100 flex items-center justify-center border border-slate-200 text-slate-400`}>
      <User className="w-4 h-4" />
    </div>
  );
  
  const initials = name.split(' ').map(n => n[0]).join('').toUpperCase().substring(0, 2);
  
  // Custom color palette matching the mockup assignees
  const colors = {
    'John Miller': 'bg-blue-100 text-blue-800 border-blue-200',
    'Alice Smith': 'bg-purple-100 text-purple-800 border-purple-200',
    'Robert Brown': 'bg-emerald-100 text-emerald-800 border-emerald-200',
    'Emily Davis': 'bg-amber-100 text-amber-800 border-amber-200'
  };
  const colorClass = colors[name] || 'bg-slate-100 text-slate-800 border-slate-200';

  return (
    <div className={`${size} rounded-full ${colorClass} flex items-center justify-center border font-bold text-xs select-none`} title={name}>
      {initials}
    </div>
  );
};

export default function App() {
  const [tasks, setTasks] = useState([]);
  const [users, setUsers] = useState([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [priorityFilter, setPriorityFilter] = useState('');
  const [assigneeFilter, setAssigneeFilter] = useState('');
  
  const [recommendations, setRecommendations] = useState('');
  const [recLoading, setRecLoading] = useState(false);
  const [activityLogs, setActivityLogs] = useState([]);
  
  // Chat drawer states
  const [isChatOpen, setIsChatOpen] = useState(false);
  const [chatHistory, setChatHistory] = useState([
    {
      role: 'assistant',
      content: 'Hello! I am your AI Task Orchestrator. You can assign tasks to employees in natural language, ask me to mark tasks completed, or retrieve summaries (e.g. "Create high priority task for John Miller to complete CRM migration by Friday").',
      agentLogs: []
    }
  ]);
  const [chatInput, setChatInput] = useState('');
  const [chatLoading, setChatLoading] = useState(false);
  
  // Details and creation modal states
  const [selectedTask, setSelectedTask] = useState(null);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newTaskForm, setNewTaskForm] = useState({
    title: '',
    description: '',
    priority: 'medium',
    deadline: '',
    assigned_to: ''
  });

  // Pagination states
  const [currentPage, setCurrentPage] = useState(1);
  const pageSize = 5;

  const [currentTab, setCurrentTab] = useState('dashboard'); // 'dashboard', 'tasks', 'recommendations', 'overdue', 'notifications'

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    await fetchTasks();
    await fetchUsers();
    await fetchRecommendations();
    await fetchLogs();
  };

  const fetchTasks = async (query = searchQuery, status = statusFilter, priority = priorityFilter, assignee = assigneeFilter) => {
    try {
      let url = `/api/tasks?`;
      if (query) url += `search=${encodeURIComponent(query)}&`;
      if (status) url += `status=${encodeURIComponent(status)}&`;
      if (priority) url += `priority=${encodeURIComponent(priority)}&`;
      if (assignee) url += `assigned_to=${encodeURIComponent(assignee)}&`;
      
      const res = await fetch(url);
      const data = await res.json();
      setTasks(data);
      setCurrentPage(1); // Reset to page 1 on filter/search
    } catch (e) {
      console.error("Error fetching tasks:", e);
    }
  };

  const fetchUsers = async () => {
    try {
      const res = await fetch('/api/users');
      const data = await res.json();
      setUsers(data);
    } catch (e) {
      console.error("Error fetching users:", e);
    }
  };

  const fetchRecommendations = async () => {
    setRecLoading(true);
    try {
      const res = await fetch('/api/recommendations');
      const data = await res.json();
      setRecommendations(data.recommendation);
    } catch (e) {
      console.error("Error fetching recommendations:", e);
    } finally {
      setRecLoading(false);
    }
  };

  const fetchLogs = async () => {
    try {
      const res = await fetch('/api/logs');
      const data = await res.json();
      setActivityLogs(data);
    } catch (e) {
      console.error("Error fetching logs:", e);
    }
  };

  const handleSearch = (e) => {
    setSearchQuery(e.target.value);
    fetchTasks(e.target.value, statusFilter, priorityFilter, assigneeFilter);
  };

  const handleFilterChange = (type, val) => {
    let s = statusFilter, p = priorityFilter, a = assigneeFilter;
    if (type === 'status') { setStatusFilter(val); s = val; }
    if (type === 'priority') { setPriorityFilter(val); p = val; }
    if (type === 'assignee') { setAssigneeFilter(val); a = val; }
    fetchTasks(searchQuery, s, p, a);
  };

  const handleChatSubmit = async (e) => {
    e.preventDefault();
    if (!chatInput.trim() || chatLoading) return;
    
    const userMsg = chatInput;
    setChatInput('');
    setChatHistory(prev => [...prev, { role: 'user', content: userMsg }]);
    setChatLoading(true);
    
    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: userMsg })
      });
      const data = await res.json();
      
      setChatHistory(prev => [...prev, {
        role: 'assistant',
        content: data.response,
        agentLogs: data.agent_logs
      }]);
      
      await fetchData();
    } catch (error) {
      setChatHistory(prev => [...prev, {
        role: 'assistant',
        content: 'Error: Failed to communicate with agent orchestrator.',
        agentLogs: []
      }]);
    } finally {
      setChatLoading(false);
    }
  };

  const handleCreateTask = async (e) => {
    e.preventDefault();
    try {
      const res = await fetch('/api/tasks', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          title: newTaskForm.title,
          description: newTaskForm.description,
          priority: newTaskForm.priority,
          status: 'pending',
          deadline: newTaskForm.deadline ? new Date(newTaskForm.deadline).toISOString() : null,
          assigned_to: newTaskForm.assigned_to ? parseInt(newTaskForm.assigned_to) : null
        })
      });
      
      if (res.ok) {
        setShowCreateModal(false);
        setNewTaskForm({ title: '', description: '', priority: 'medium', deadline: '', assigned_to: '' });
        await fetchData();
      }
    } catch (e) {
      console.error("Error creating task:", e);
    }
  };

  const handleCompleteTask = async (taskId) => {
    try {
      const res = await fetch('/api/tasks/complete', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ task_id: taskId })
      });
      if (res.ok) {
        if (selectedTask) {
          setSelectedTask(prev => prev ? { ...prev, status: 'completed' } : null);
        }
        await fetchData();
      }
    } catch (e) {
      console.error("Error completing task:", e);
    }
  };

  // Computations for Stat Cards
  const totalTasksCount = tasks.length;
  const pendingTasksCount = tasks.filter(t => t.status === 'pending' || t.status === 'in_progress').length;
  const completedTasksCount = tasks.filter(t => t.status === 'completed').length;
  const overdueTasksCount = tasks.filter(t => t.status === 'overdue').length;

  // Filtered lists
  const overdueTasks = tasks.filter(t => t.status === 'overdue');
  const upcomingDeadlines = tasks
    .filter(t => (t.status === 'pending' || t.status === 'in_progress') && t.deadline)
    .sort((a, b) => new Date(a.deadline) - new Date(b.deadline))
    .slice(0, 3);

  // Pagination helper
  const paginatedTasks = tasks.slice((currentPage - 1) * pageSize, currentPage * pageSize);
  const totalPages = Math.ceil(tasks.length / pageSize) || 1;

  // Helper to format deadline
  const formatDeadlineDate = (dateStr) => {
    if (!dateStr) return 'No Deadline';
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
  };

  const formatRelativeDue = (dateStr) => {
    if (!dateStr) return '';
    const diffDays = Math.ceil((new Date(dateStr) - new Date()) / 86400000);
    if (diffDays < 0) return 'Overdue';
    if (diffDays === 0) return 'Due Today';
    if (diffDays === 1) return 'Due Tomorrow';
    return `Due in ${diffDays} days`;
  };

  // Map database status string to UI table badge
  const renderStatusBadge = (status) => {
    if (status === 'completed') {
      return (
        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-100">
          Done
        </span>
      );
    } else if (status === 'in_progress') {
      return (
        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-50 text-blue-700 border border-blue-100">
          In Progress
        </span>
      );
    } else {
      // pending or overdue -> Open in mockup
      return (
        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-indigo-50 text-indigo-700 border border-indigo-100">
          Open
        </span>
      );
    }
  };

  const renderPriorityBadge = (prio) => {
    const p = prio.toLowerCase();
    if (p === 'high') {
      return (
        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-rose-50 text-rose-700 border border-rose-100">
          High
        </span>
      );
    } else if (p === 'medium') {
      return (
        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-50 text-amber-700 border border-amber-100">
          Medium
        </span>
      );
    } else {
      return (
        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-50 text-emerald-700 border border-emerald-100">
          Low
        </span>
      );
    }
  };

  return (
    <div className="min-h-screen bg-[#f8fafc] text-slate-800 flex flex-col md:flex-row antialiased font-sans">
      
      {/* Sidebar - Matching Mockup exactly */}
      <aside className="w-full md:w-64 bg-white border-r border-slate-100 flex flex-col justify-between p-6 md:sticky md:top-0 md:h-screen z-40">
        <div className="space-y-8">
          
          {/* Brand Logo checkmark */}
          <div className="flex items-center space-x-3 px-2">
            <div className="bg-blue-600 p-2.5 rounded-xl text-white shadow-md shadow-blue-100 flex items-center justify-center">
              <CheckSquare className="w-5 h-5 stroke-[2.5]" />
            </div>
            <div>
              <h1 className="text-base font-bold font-outfit text-slate-900 tracking-tight leading-none">AI Task Manager</h1>
              <span className="text-[10px] tracking-wider text-slate-400 font-semibold uppercase block mt-1">Multi-Agent Hub</span>
            </div>
          </div>

          {/* Navigation Links */}
          <nav className="space-y-1.5">
            <button 
              onClick={() => { setCurrentTab('dashboard'); fetchTasks('', '', '', ''); }}
              className={`w-full flex items-center space-x-3 px-4 py-3 rounded-xl text-xs font-bold transition-all duration-200 ${
                currentTab === 'dashboard' 
                  ? 'bg-blue-50 text-blue-600' 
                  : 'text-slate-500 hover:bg-slate-50 hover:text-slate-900'
              }`}
            >
              <Home className="w-4 h-4" />
              <span>Dashboard</span>
            </button>
            
            <button 
              onClick={() => { setCurrentTab('tasks'); fetchTasks('', '', '', ''); }}
              className={`w-full flex items-center space-x-3 px-4 py-3 rounded-xl text-xs font-bold transition-all duration-200 ${
                currentTab === 'tasks' 
                  ? 'bg-blue-50 text-blue-600' 
                  : 'text-slate-500 hover:bg-slate-50 hover:text-slate-900'
              }`}
            >
              <ClipboardList className="w-4 h-4" />
              <span>Tasks</span>
            </button>
            
            <button 
              onClick={() => setShowCreateModal(true)}
              className="w-full flex items-center space-x-3 px-4 py-3 rounded-xl text-xs font-bold text-slate-500 hover:bg-slate-50 hover:text-slate-900 transition-all duration-200"
            >
              <Plus className="w-4 h-4" />
              <span>Create Task</span>
            </button>
            
            <button 
              onClick={() => setCurrentTab('recommendations')}
              className={`w-full flex items-center space-x-3 px-4 py-3 rounded-xl text-xs font-bold transition-all duration-200 ${
                currentTab === 'recommendations' 
                  ? 'bg-blue-50 text-blue-600' 
                  : 'text-slate-500 hover:bg-slate-50 hover:text-slate-900'
              }`}
            >
              <Sparkles className="w-4 h-4" />
              <span>Recommendations</span>
            </button>
            
            <button 
              onClick={() => { setCurrentTab('tasks'); fetchTasks('', 'overdue', '', ''); }}
              className={`w-full flex items-center space-x-3 px-4 py-3 rounded-xl text-xs font-bold transition-all duration-200 ${
                currentTab === 'overdue' 
                  ? 'bg-blue-50 text-blue-600' 
                  : 'text-slate-500 hover:bg-slate-50 hover:text-slate-900'
              }`}
            >
              <Clock className="w-4 h-4" />
              <span>Overdue Tasks</span>
            </button>

            <button 
              onClick={() => setCurrentTab('notifications')}
              className={`w-full flex items-center space-x-3 px-4 py-3 rounded-xl text-xs font-bold transition-all duration-200 ${
                currentTab === 'notifications' 
                  ? 'bg-blue-50 text-blue-600' 
                  : 'text-slate-500 hover:bg-slate-50 hover:text-slate-900'
              }`}
            >
              <Bell className="w-4 h-4" />
              <span>Notifications</span>
            </button>
            
            <button 
              onClick={() => setCurrentTab('settings')}
              className={`w-full flex items-center space-x-3 px-4 py-3 rounded-xl text-xs font-bold transition-all duration-200 ${
                currentTab === 'settings' 
                  ? 'bg-blue-50 text-blue-600' 
                  : 'text-slate-500 hover:bg-slate-50 hover:text-slate-900'
              }`}
            >
              <Settings className="w-4 h-4" />
              <span>Settings</span>
            </button>
          </nav>
        </div>

        {/* User indicator & logout at bottom */}
        <div className="border-t border-slate-100 pt-6 space-y-4">
          <div className="flex items-center space-x-3 px-2">
            <UserAvatar name="John Miller" size="w-9 h-9" />
            <div className="flex-1 min-w-0">
              <span className="text-xs font-bold text-slate-800 block truncate">John Miller</span>
              <span className="text-[10px] text-slate-400 block leading-none mt-1">Project Manager</span>
            </div>
          </div>
          <button 
            onClick={() => alert("Logged out.")}
            className="w-full flex items-center space-x-3 px-4 py-2.5 rounded-xl text-xs font-bold text-rose-600 hover:bg-rose-50 transition-all duration-250"
          >
            <LogOut className="w-4 h-4" />
            <span>Logout</span>
          </button>
        </div>
      </aside>

      {/* Main Container Area */}
      <div className="flex-1 flex flex-col min-w-0 bg-[#f8fafc]">
        
        {/* Top Header bar */}
        <header className="bg-white border-b border-slate-100 py-4 px-8 flex justify-between items-center sticky top-0 z-30">
          
          {/* Search bar with right aligned Magnifier Icon */}
          <div className="relative w-80 max-w-sm">
            <input
              type="text"
              value={searchQuery}
              onChange={handleSearch}
              placeholder="Search tasks..."
              className="w-full bg-[#f8fafc] border border-slate-200 rounded-xl py-2 px-4 pr-10 text-xs placeholder-slate-400 focus:outline-none focus:bg-white focus:border-blue-500 focus:ring-1 focus:ring-blue-500/20 transition-all"
            />
            <Search className="absolute right-3 top-2.5 w-4 h-4 text-slate-400 pointer-events-none" />
          </div>
          
          {/* Notification bell & profile information */}
          <div className="flex items-center space-x-6">
            <button 
              onClick={() => setCurrentTab('notifications')}
              className="relative p-2 text-slate-400 hover:text-slate-800 hover:bg-slate-50 rounded-xl transition-all"
            >
              <Bell className="w-5 h-5" />
              <span className="absolute top-1.5 right-1.5 w-4 h-4 bg-rose-500 text-[9px] font-bold text-white rounded-full flex items-center justify-center border border-white">
                3
              </span>
            </button>
            <button className="p-2 text-slate-400 hover:text-slate-800 hover:bg-slate-50 rounded-xl transition-all">
              <Settings className="w-5 h-5" />
            </button>
            
            {/* Divider */}
            <div className="h-6 w-px bg-slate-200"></div>
            
            {/* Header User profile */}
            <div className="flex items-center space-x-3 cursor-pointer select-none">
              <UserAvatar name="John Miller" size="w-8 h-8" />
              <div className="hidden sm:block text-left">
                <span className="text-xs font-bold text-slate-800 block">John Miller</span>
                <span className="text-[10px] text-slate-400 block mt-0.5">Project Manager</span>
              </div>
              <ChevronDown className="w-4 h-4 text-slate-400" />
            </div>
          </div>
        </header>

        {/* Dashboard Content */}
        <main className="flex-1 p-8 overflow-y-auto space-y-8">
          
          {currentTab === 'dashboard' && (
            <>
              {/* Stat Cards Row - Side by Side layout matching mockup */}
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                
                {/* Total Tasks */}
                <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm flex flex-col justify-between min-h-[140px]">
                  <div className="flex justify-between items-start">
                    <div>
                      <span className="text-3xl font-extrabold text-slate-900 block leading-tight">{totalTasksCount}</span>
                      <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider block mt-1">Total Tasks</span>
                    </div>
                    <div className="bg-blue-50 p-3 rounded-xl text-blue-600">
                      <CheckSquare className="w-5 h-5 stroke-[2.5]" />
                    </div>
                  </div>
                  {/* Inline Trend chart */}
                  <div className="mt-2.5">
                    <svg viewBox="0 0 120 20" className="w-full h-5">
                      <path d="M 0 18 C 20 10, 40 5, 60 14 C 80 22, 100 8, 120 2" fill="none" stroke="#2563eb" strokeWidth="2.5" strokeLinecap="round" />
                    </svg>
                  </div>
                  <div className="flex items-center space-x-1.5 mt-3 text-[11px] text-emerald-600 font-bold">
                    <span>↑ 12%</span>
                    <span className="text-slate-400 font-medium">from last week</span>
                  </div>
                </div>

                {/* Pending Tasks */}
                <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm flex flex-col justify-between min-h-[140px]">
                  <div className="flex justify-between items-start">
                    <div>
                      <span className="text-3xl font-extrabold text-slate-900 block leading-tight">{pendingTasksCount}</span>
                      <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider block mt-1">Pending Tasks</span>
                    </div>
                    <div className="bg-amber-50 p-3 rounded-xl text-amber-600">
                      <Clock className="w-5 h-5 stroke-[2.5]" />
                    </div>
                  </div>
                  {/* Inline Trend chart */}
                  <div className="mt-2.5">
                    <svg viewBox="0 0 120 20" className="w-full h-5">
                      <path d="M 0 15 C 20 15, 40 8, 60 17 C 80 25, 100 5, 120 12" fill="none" stroke="#f59e0b" strokeWidth="2.5" strokeLinecap="round" />
                    </svg>
                  </div>
                  <div className="flex items-center space-x-1.5 mt-3 text-[11px] text-emerald-600 font-bold">
                    <span>↑ 8%</span>
                    <span className="text-slate-400 font-medium">from last week</span>
                  </div>
                </div>

                {/* Completed Tasks */}
                <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm flex flex-col justify-between min-h-[140px]">
                  <div className="flex justify-between items-start">
                    <div>
                      <span className="text-3xl font-extrabold text-slate-900 block leading-tight">{completedTasksCount}</span>
                      <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider block mt-1">Completed Tasks</span>
                    </div>
                    <div className="bg-emerald-50 p-3 rounded-xl text-emerald-600">
                      <CheckCircle2 className="w-5 h-5 stroke-[2.5]" />
                    </div>
                  </div>
                  {/* Inline Trend chart */}
                  <div className="mt-2.5">
                    <svg viewBox="0 0 120 20" className="w-full h-5">
                      <path d="M 0 16 C 20 16, 40 18, 60 10 C 80 2, 100 16, 120 8" fill="none" stroke="#10b981" strokeWidth="2.5" strokeLinecap="round" />
                    </svg>
                  </div>
                  <div className="flex items-center space-x-1.5 mt-3 text-[11px] text-emerald-600 font-bold">
                    <span>↑ 15%</span>
                    <span className="text-slate-400 font-medium">from last week</span>
                  </div>
                </div>

                {/* Overdue Tasks */}
                <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm flex flex-col justify-between min-h-[140px]">
                  <div className="flex justify-between items-start">
                    <div>
                      <span className="text-3xl font-extrabold text-slate-900 block leading-tight">{overdueTasksCount}</span>
                      <span className="text-xs font-semibold text-slate-400 uppercase tracking-wider block mt-1">Overdue Tasks</span>
                    </div>
                    <div className="bg-rose-50 p-3 rounded-xl text-rose-600">
                      <AlertTriangle className="w-5 h-5 stroke-[2.5]" />
                    </div>
                  </div>
                  {/* Inline Trend chart */}
                  <div className="mt-2.5">
                    <svg viewBox="0 0 120 20" className="w-full h-5">
                      <path d="M 0 19 C 20 19, 40 3, 60 7 C 80 11, 100 18, 120 15" fill="none" stroke="#ef4444" strokeWidth="2.5" strokeLinecap="round" />
                    </svg>
                  </div>
                  <div className="flex items-center space-x-1.5 mt-3 text-[11px] text-rose-600 font-bold">
                    <span>↓ 20%</span>
                    <span className="text-slate-400 font-medium">from last week</span>
                  </div>
                </div>
              </div>

              {/* Main split sections */}
              <div className="grid grid-cols-1 xl:grid-cols-3 gap-8 items-start">
                
                {/* Left 2 columns: Task Table + Upcoming Deadlines */}
                <div className="xl:col-span-2 space-y-8">
                  
                  {/* My Tasks Table Card */}
                  <div className="bg-white rounded-2xl border border-slate-100 shadow-sm overflow-hidden flex flex-col justify-between min-h-[440px]">
                    <div>
                      <div className="p-6 border-b border-slate-100 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
                        <div>
                          <h3 className="text-base font-bold text-slate-800">My Tasks</h3>
                        </div>
                        
                        {/* Filters matching Mockup */}
                        <div className="flex flex-wrap gap-2.5 items-center">
                          <select
                            value={statusFilter}
                            onChange={(e) => handleFilterChange('status', e.target.value)}
                            className="bg-white border border-slate-200 rounded-xl px-3 py-1.5 text-xs text-slate-700 focus:outline-none focus:ring-1 focus:ring-blue-500/20"
                          >
                            <option value="">All Status</option>
                            <option value="pending">Open</option>
                            <option value="in_progress">In Progress</option>
                            <option value="completed">Done</option>
                            <option value="overdue">Overdue</option>
                          </select>
                          
                          <select
                            value={priorityFilter}
                            onChange={(e) => handleFilterChange('priority', e.target.value)}
                            className="bg-white border border-slate-200 rounded-xl px-3 py-1.5 text-xs text-slate-700 focus:outline-none focus:ring-1 focus:ring-blue-500/20"
                          >
                            <option value="">All Priority</option>
                            <option value="low">Low</option>
                            <option value="medium">Medium</option>
                            <option value="high">High</option>
                          </select>
                          
                          <button 
                            onClick={() => setShowCreateModal(true)}
                            className="bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs px-4 py-2 rounded-xl flex items-center space-x-1.5 shadow-sm transition-all"
                          >
                            <Plus className="w-4 h-4" />
                            <span>Create Task</span>
                          </button>
                        </div>
                      </div>

                      <div className="overflow-x-auto">
                        <table className="w-full text-left border-collapse text-xs">
                          <thead>
                            <tr className="border-b border-slate-100 text-slate-400 font-bold uppercase tracking-wider text-[10px]">
                              <th className="py-4 px-6">Task</th>
                              <th className="py-4 px-6">Assignee</th>
                              <th className="py-4 px-6">Priority</th>
                              <th className="py-4 px-6">Status</th>
                              <th className="py-4 px-6">Due Date</th>
                              <th className="py-4 px-6 text-center">Actions</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-slate-100 text-slate-700">
                            {paginatedTasks.length === 0 ? (
                              <tr>
                                <td colSpan="6" className="py-12 text-center text-slate-400 italic">
                                  No tasks found on the board.
                                </td>
                              </tr>
                            ) : (
                              paginatedTasks.map(t => {
                                const isOverdue = t.status === 'overdue' || (t.status !== 'completed' && t.deadline && new Date(t.deadline) < new Date());
                                return (
                                  <tr key={t.id} className="hover:bg-slate-50/50 transition-colors">
                                    <td className="py-4 px-6 font-bold text-slate-800 max-w-[200px] truncate">
                                      {t.title}
                                    </td>
                                    <td className="py-4 px-6">
                                      <div className="flex items-center space-x-2.5">
                                        <UserAvatar name={t.assignee ? t.assignee.name : null} size="w-6 h-6" />
                                        <span className="font-semibold text-slate-700">{t.assignee ? t.assignee.name : 'Unassigned'}</span>
                                      </div>
                                    </td>
                                    <td className="py-4 px-6">
                                      {renderPriorityBadge(t.priority)}
                                    </td>
                                    <td className="py-4 px-6">
                                      {renderStatusBadge(t.status)}
                                    </td>
                                    <td className={`py-4 px-6 font-bold ${isOverdue ? 'text-rose-600' : 'text-slate-500'}`}>
                                      {formatDeadlineDate(t.deadline)}
                                    </td>
                                    <td className="py-4 px-6 text-center">
                                      <div className="flex items-center justify-center space-x-1.5">
                                        <button 
                                          onClick={() => setSelectedTask(t)}
                                          className="text-slate-400 hover:text-blue-600 p-1.5 rounded-lg hover:bg-slate-100 transition-all"
                                          title="View detail"
                                        >
                                          <Eye className="w-4 h-4" />
                                        </button>
                                        <button className="text-slate-400 hover:text-slate-650 p-1.5 rounded-lg hover:bg-slate-100 transition-all">
                                          <MoreVertical className="w-4 h-4" />
                                        </button>
                                      </div>
                                    </td>
                                  </tr>
                                );
                              })
                            )}
                          </tbody>
                        </table>
                      </div>
                    </div>
                    
                    {/* Pagination matching mockup */}
                    <div className="p-4 border-t border-slate-100 flex justify-between items-center text-[11px] text-slate-400 bg-slate-50/20">
                      <span>
                        Showing {Math.min((currentPage - 1) * pageSize + 1, tasks.length)} to {Math.min(currentPage * pageSize, tasks.length)} of {tasks.length} tasks
                      </span>
                      <div className="flex space-x-1">
                        <button 
                          disabled={currentPage === 1}
                          onClick={() => setCurrentPage(prev => Math.max(prev - 1, 1))}
                          className="px-2.5 py-1 border border-slate-200 rounded-lg text-slate-500 hover:bg-slate-50 disabled:opacity-40 disabled:hover:bg-transparent transition-all"
                        >
                          ‹
                        </button>
                        {[...Array(totalPages)].map((_, idx) => (
                          <button
                            key={idx}
                            onClick={() => setCurrentPage(idx + 1)}
                            className={`px-2.5 py-1 rounded-lg font-bold border transition-all ${
                              currentPage === idx + 1 
                                ? 'bg-blue-600 border-blue-600 text-white' 
                                : 'border-slate-200 text-slate-600 hover:bg-slate-50'
                            }`}
                          >
                            {idx + 1}
                          </button>
                        ))}
                        <button 
                          disabled={currentPage === totalPages}
                          onClick={() => setCurrentPage(prev => Math.min(prev + 1, totalPages))}
                          className="px-2.5 py-1 border border-slate-200 rounded-lg text-slate-500 hover:bg-slate-50 disabled:opacity-40 disabled:hover:bg-transparent transition-all"
                        >
                          ›
                        </button>
                      </div>
                    </div>
                  </div>

                  {/* Upcoming Deadlines Card */}
                  <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
                    <h3 className="font-bold text-slate-800 flex items-center space-x-2.5 mb-5">
                      <Calendar className="w-5 h-5 text-slate-500" />
                      <span>Upcoming Deadlines</span>
                    </h3>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
                      {upcomingDeadlines.map(t => {
                        const relativeStr = formatRelativeDue(t.deadline);
                        const isHighUrgent = relativeStr === 'Due Tomorrow' || relativeStr === 'Due Today' || relativeStr === 'Overdue';
                        return (
                          <div key={t.id} className="bg-[#f8fafc]/60 p-4 rounded-xl border border-slate-100 flex justify-between items-center hover:shadow-sm transition-all duration-200">
                            <div className="flex items-center space-x-3.5">
                              <div className="bg-blue-50 p-2.5 rounded-lg text-blue-600 flex items-center justify-center">
                                <Calendar className="w-4 h-4" />
                              </div>
                              <div>
                                <h4 className="font-bold text-xs text-slate-800 leading-tight block">{t.title}</h4>
                                <span className={`text-[10px] font-semibold mt-1.5 block ${isHighUrgent ? 'text-rose-500' : 'text-slate-400'}`}>
                                  {relativeStr}, {new Date(t.deadline).toLocaleDateString('en-US', { day: 'numeric', month: 'short' })}
                                </span>
                              </div>
                            </div>
                            {renderPriorityBadge(t.priority)}
                          </div>
                        );
                      })}
                      {upcomingDeadlines.length === 0 && (
                        <p className="text-xs text-slate-400 italic md:col-span-3 text-center py-4">No upcoming pending deadlines.</p>
                      )}
                    </div>
                    <div className="mt-4 pt-2 text-right">
                      <button 
                        onClick={() => setCurrentTab('tasks')}
                        className="text-xs font-bold text-blue-600 hover:text-blue-500 transition-colors inline-flex items-center space-x-1"
                      >
                        <span>View full calendar</span>
                        <span>→</span>
                      </button>
                    </div>
                  </div>

                </div>

                {/* Right 1 column: AI Recommendations & Recent Notifications */}
                <div className="space-y-8">
                  
                  {/* AI Recommendations */}
                  <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm flex flex-col justify-between">
                    <div>
                      <div className="flex justify-between items-center mb-4">
                        <h3 className="font-bold text-sm text-slate-800 flex items-center space-x-2">
                          <Sparkles className="w-4 h-4 text-violet-500" />
                          <span>AI Recommendations</span>
                        </h3>
                        <button 
                          onClick={fetchRecommendations}
                          disabled={recLoading}
                          className="text-slate-400 hover:text-slate-700 transition-colors"
                        >
                          <RotateCw className={`w-3.5 h-3.5 ${recLoading ? 'animate-spin' : ''}`} />
                        </button>
                      </div>

                      {/* Concentric Target Concentrated Card matching mockup */}
                      <div className="bg-indigo-50/60 border border-indigo-100 p-4 rounded-xl mb-5">
                        <div className="flex items-start space-x-3">
                          <div className="bg-violet-600 p-2.5 rounded-lg text-white shadow-sm flex items-center justify-center mt-0.5">
                            <Sparkles className="w-4 h-4" />
                          </div>
                          <div>
                            <span className="text-[10px] font-bold text-violet-700 uppercase tracking-wider block">Focus on: Deploy frontend to production</span>
                            <span className="text-xs font-semibold text-slate-650 leading-relaxed block mt-1">High priority and nearest deadline</span>
                          </div>
                        </div>
                      </div>
                      
                      <div className="space-y-3.5">
                        <div className="flex items-start space-x-3 text-xs">
                          <div className="bg-amber-50 p-1.5 rounded-lg text-amber-600 mt-0.5">
                            <Clock className="w-3.5 h-3.5" />
                          </div>
                          <p className="text-slate-650 leading-relaxed font-semibold">You have {tasks.filter(t => t.priority === 'high' && t.status !== 'completed').length} high priority tasks due this week</p>
                        </div>

                        <div className="flex items-start space-x-3 text-xs">
                          <div className="bg-emerald-50 p-1.5 rounded-lg text-emerald-600 mt-0.5">
                            <Check className="w-3.5 h-3.5" />
                          </div>
                          <p className="text-slate-650 leading-relaxed font-semibold">Consider completing CRM system migration</p>
                        </div>

                        <div className="flex items-start space-x-3 text-xs">
                          <div className="bg-rose-50 p-1.5 rounded-lg text-rose-600 mt-0.5">
                            <AlertTriangle className="w-3.5 h-3.5" />
                          </div>
                          <p className="text-slate-650 leading-relaxed font-semibold">{overdueTasksCount} tasks are overdue. Review now.</p>
                        </div>
                      </div>
                    </div>
                    
                    <div className="mt-6 pt-3 border-t border-slate-50">
                      <button 
                        onClick={() => setCurrentTab('recommendations')}
                        className="text-xs font-bold text-blue-600 hover:text-blue-500 transition-colors inline-flex items-center space-x-1"
                      >
                        <span>View all recommendations</span>
                        <span>→</span>
                      </button>
                    </div>
                  </div>

                  {/* Recent Notifications (mockup styled activity log) */}
                  <div className="bg-white p-6 rounded-2xl border border-slate-100 shadow-sm">
                    <h3 className="font-bold text-sm text-slate-800 flex items-center space-x-2 mb-5">
                      <Bell className="w-4 h-4 text-slate-500" />
                      <span>Recent Notifications</span>
                    </h3>
                    
                    <div className="space-y-4">
                      
                      <div className="flex items-start justify-between text-xs">
                        <div className="flex items-start space-x-3">
                          <div className="bg-emerald-50 p-2 rounded-lg text-emerald-600 mt-0.5">
                            <Clock className="w-3.5 h-3.5" />
                          </div>
                          <div>
                            <p className="text-slate-700 font-bold leading-snug">Reminder: Deploy frontend due tomorrow</p>
                            <span className="text-[10px] text-slate-400 mt-1 block">10:00 AM</span>
                          </div>
                        </div>
                      </div>

                      <div className="flex items-start justify-between text-xs">
                        <div className="flex items-start space-x-3">
                          <div className="bg-blue-50 p-2 rounded-lg text-blue-600 mt-0.5">
                            <CheckSquare className="w-3.5 h-3.5" />
                          </div>
                          <div>
                            <p className="text-slate-700 font-bold leading-snug">Task "CRM system migration" updated</p>
                            <span className="text-[10px] text-slate-400 mt-1 block">Yesterday</span>
                          </div>
                        </div>
                      </div>

                      <div className="flex items-start justify-between text-xs">
                        <div className="flex items-start space-x-3">
                          <div className="bg-amber-50 p-2 rounded-lg text-amber-600 mt-0.5">
                            <User className="w-3.5 h-3.5" />
                          </div>
                          <div>
                            <p className="text-slate-700 font-bold leading-snug">New task assigned by Alice Smith</p>
                            <span className="text-[10px] text-slate-400 mt-1 block">May 20, 2024</span>
                          </div>
                        </div>
                      </div>

                      <div className="flex items-start justify-between text-xs">
                        <div className="flex items-start space-x-3">
                          <div className="bg-rose-50 p-2 rounded-lg text-rose-600 mt-0.5">
                            <AlertTriangle className="w-3.5 h-3.5" />
                          </div>
                          <div>
                            <p className="text-slate-700 font-bold leading-snug">Task "Database performance review" is overdue</p>
                            <span className="text-[10px] text-slate-400 mt-1 block">May 19, 2024</span>
                          </div>
                        </div>
                      </div>

                    </div>

                    <div className="mt-6 pt-3 border-t border-slate-50">
                      <button 
                        onClick={() => setCurrentTab('notifications')}
                        className="text-xs font-bold text-blue-600 hover:text-blue-500 transition-colors inline-flex items-center space-x-1"
                      >
                        <span>View all notifications</span>
                        <span>→</span>
                      </button>
                    </div>
                  </div>

                </div>
              </div>
            </>
          )}

          {/* Full Tasks List View */}
          {currentTab === 'tasks' && (
            <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-6 space-y-6">
              <div className="flex justify-between items-center border-b border-slate-100 pb-4">
                <div>
                  <h3 className="text-lg font-bold text-slate-800">Task List Board</h3>
                  <p className="text-xs text-slate-400 mt-0.5">Browse and inspect all tasks in the project</p>
                </div>
                <button 
                  onClick={() => setShowCreateModal(true)}
                  className="bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs px-4 py-2 rounded-xl flex items-center space-x-1.5 shadow-sm transition-all"
                >
                  <Plus className="w-4 h-4" />
                  <span>Create Task</span>
                </button>
              </div>

              {/* Filtering Controls */}
              <div className="flex flex-wrap gap-3">
                <input
                  type="text"
                  value={searchQuery}
                  onChange={handleSearch}
                  placeholder="Search title..."
                  className="bg-slate-50 border border-slate-200 rounded-xl px-3 py-2 text-xs focus:outline-none focus:bg-white focus:border-blue-500 transition-all w-full sm:w-64"
                />
                
                <select
                  value={statusFilter}
                  onChange={(e) => handleFilterChange('status', e.target.value)}
                  className="bg-white border border-slate-200 rounded-xl px-3 py-2 text-xs text-slate-700"
                >
                  <option value="">All Status</option>
                  <option value="pending">Open</option>
                  <option value="in_progress">In Progress</option>
                  <option value="completed">Done</option>
                  <option value="overdue">Overdue</option>
                </select>

                <select
                  value={priorityFilter}
                  onChange={(e) => handleFilterChange('priority', e.target.value)}
                  className="bg-white border border-slate-200 rounded-xl px-3 py-2 text-xs text-slate-700"
                >
                  <option value="">All Priorities</option>
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                </select>

                <select
                  value={assigneeFilter}
                  onChange={(e) => handleFilterChange('assignee', e.target.value)}
                  className="bg-white border border-slate-200 rounded-xl px-3 py-2 text-xs text-slate-700"
                >
                  <option value="">All Assignees</option>
                  {users.map(u => (
                    <option key={u.id} value={u.id}>{u.name}</option>
                  ))}
                </select>
              </div>

              <div className="overflow-x-auto border border-slate-100 rounded-2xl">
                <table className="w-full text-left border-collapse text-xs">
                  <thead>
                    <tr className="border-b border-slate-100 bg-slate-50/30 text-slate-400 font-bold uppercase tracking-wider text-[10px]">
                      <th className="py-4 px-6">Task</th>
                      <th className="py-4 px-6">Assignee</th>
                      <th className="py-4 px-6">Priority</th>
                      <th className="py-4 px-6">Status</th>
                      <th className="py-4 px-6">Due Date</th>
                      <th className="py-4 px-6 text-center">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 text-slate-700">
                    {tasks.map(t => {
                      const isOverdue = t.status === 'overdue' || (t.status !== 'completed' && t.deadline && new Date(t.deadline) < new Date());
                      return (
                        <tr key={t.id} className="hover:bg-slate-50/50">
                          <td className="py-4 px-6 font-bold text-slate-800">{t.title}</td>
                          <td className="py-4 px-6">
                            <div className="flex items-center space-x-2.5">
                              <UserAvatar name={t.assignee ? t.assignee.name : null} size="w-6 h-6" />
                              <span className="font-semibold">{t.assignee ? t.assignee.name : 'Unassigned'}</span>
                            </div>
                          </td>
                          <td className="py-4 px-6">{renderPriorityBadge(t.priority)}</td>
                          <td className="py-4 px-6">{renderStatusBadge(t.status)}</td>
                          <td className={`py-4 px-6 font-bold ${isOverdue ? 'text-rose-600' : 'text-slate-500'}`}>{formatDeadlineDate(t.deadline)}</td>
                          <td className="py-4 px-6 text-center">
                            <button 
                              onClick={() => setSelectedTask(t)} 
                              className="text-blue-600 hover:text-blue-500 font-bold px-3 py-1 rounded-lg hover:bg-blue-50 transition-all"
                            >
                              View
                            </button>
                          </td>
                        </tr>
                      );
                    })}
                    {tasks.length === 0 && (
                      <tr>
                        <td colSpan="6" className="py-8 text-center text-slate-405 italic">No tasks found.</td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Recommendations View */}
          {currentTab === 'recommendations' && (
            <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-6 space-y-6">
              <div className="flex justify-between items-center border-b border-slate-100 pb-4">
                <div>
                  <h3 className="text-lg font-bold text-slate-800 flex items-center space-x-2">
                    <Sparkles className="w-5 h-5 text-violet-500" />
                    <span>AI Task Suggestions & Workload Focus</span>
                  </h3>
                  <p className="text-xs text-slate-450 mt-0.5">Proactive agent advice analyzed directly from database metrics</p>
                </div>
                <button 
                  onClick={fetchRecommendations}
                  disabled={recLoading}
                  className="bg-slate-50 hover:bg-slate-100 p-2.5 rounded-xl border border-slate-200 text-slate-500 transition-all flex items-center justify-center"
                >
                  <RotateCw className={`w-4 h-4 ${recLoading ? 'animate-spin' : ''}`} />
                </button>
              </div>

              {recLoading ? (
                <div className="py-16 text-center space-y-3">
                  <div className="w-6 h-6 border-2 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto"></div>
                  <p className="text-xs text-slate-450 italic">AI Agent synthesizing workload metrics...</p>
                </div>
              ) : (
                <div className="bg-slate-50/50 p-6 rounded-2xl border border-slate-100 prose prose-slate max-w-none text-slate-700">
                  {renderMarkdown(recommendations || "No recommendations generated yet. Try refreshing.")}
                </div>
              )}
            </div>
          )}

          {/* Audit Logs View / Notifications */}
          {currentTab === 'notifications' && (
            <div className="bg-white rounded-2xl border border-slate-100 shadow-sm p-6 space-y-6">
              <div className="flex justify-between items-center border-b border-slate-100 pb-4">
                <div>
                  <h3 className="text-lg font-bold text-slate-800">Multi-Agent Action Trace Logs</h3>
                  <p className="text-xs text-slate-400 mt-0.5">Audit trail of autonomous steps executed by the orchestrator graph</p>
                </div>
                <button 
                  onClick={fetchLogs}
                  className="bg-slate-50 hover:bg-slate-100 p-2 rounded-xl text-slate-500 transition-all"
                >
                  <RotateCw className="w-4 h-4" />
                </button>
              </div>

              <div className="space-y-4 max-h-[600px] overflow-y-auto custom-scroll pr-2">
                {activityLogs.map((log) => (
                  <div key={log.id} className="bg-slate-50/60 p-4 rounded-xl border border-slate-100 flex flex-col space-y-2 text-xs">
                    <div className="flex justify-between items-center text-[10px] text-slate-400 font-mono">
                      <span className="text-blue-600 font-bold">🤖 {log.agent}</span>
                      <span>{new Date(log.created_at).toLocaleString()}</span>
                    </div>
                    <div>
                      <strong className="text-[10px] text-slate-400 uppercase tracking-wide">Input Query:</strong> 
                      <span className="text-slate-700 ml-1.5">{log.input}</span>
                    </div>
                    <div className="text-slate-750 font-mono text-[11px] bg-white p-3 rounded-lg border border-slate-100 mt-1">
                      <strong className="text-[9px] text-blue-600 font-sans block mb-1 uppercase tracking-wider">Agent Result:</strong> 
                      {log.output}
                    </div>
                  </div>
                ))}
                {activityLogs.length === 0 && (
                  <p className="text-xs text-slate-400 italic text-center py-8">No activities logged yet.</p>
                )}
              </div>
            </div>
          )}

        </main>
      </div>

      {/* Floating Chat Bubble at Bottom Right */}
      <button
        onClick={() => setIsChatOpen(true)}
        className="fixed bottom-6 right-6 bg-blue-600 hover:bg-blue-500 text-white rounded-full px-4.5 py-3.5 flex items-center space-x-2 shadow-xl hover:shadow-2xl transition-all duration-200 z-50 animate-bounce [animation-duration:3s]"
      >
        <Sparkles className="w-4 h-4" />
        <span className="text-xs font-bold tracking-tight">AI Agent Assistant</span>
      </button>

      {/* Sliding Drawer for AI Chat - from Right Side */}
      {isChatOpen && (
        <div className="fixed inset-0 z-50 flex justify-end">
          {/* Overlay background */}
          <div 
            onClick={() => setIsChatOpen(false)}
            className="absolute inset-0 bg-slate-900/20 backdrop-blur-sm transition-opacity"
          />
          
          {/* Drawer container */}
          <div className="relative w-full max-w-md bg-white h-full shadow-2xl flex flex-col z-50 border-l border-slate-150 transform transition-transform duration-300">
            
            {/* Drawer Header */}
            <div className="bg-white border-b border-slate-100 p-5 flex justify-between items-center">
              <div className="flex items-center space-x-2.5">
                <div className="bg-blue-50 p-2 rounded-xl text-blue-600 flex items-center justify-center">
                  <Sparkles className="w-4 h-4 animate-pulse" />
                </div>
                <div>
                  <h3 className="font-bold text-xs uppercase tracking-wider text-slate-800">AI Assistant Terminal</h3>
                  <span className="text-[10px] text-green-500 font-bold block mt-0.5">Online • Stateful Router</span>
                </div>
              </div>
              <button 
                onClick={() => setIsChatOpen(false)}
                className="text-slate-400 hover:text-slate-800 p-1.5 rounded-lg hover:bg-slate-100 transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Chat conversations */}
            <div className="flex-1 overflow-y-auto p-5 space-y-5 bg-[#fafbfc] custom-scroll">
              {chatHistory.map((msg, i) => (
                <div key={i} className={`flex flex-col ${msg.role === 'user' ? 'items-end' : 'items-start'}`}>
                  <div className={`max-w-[90%] rounded-2xl p-4 text-xs shadow-sm ${
                    msg.role === 'user' 
                      ? 'bg-blue-600 text-white rounded-tr-none' 
                      : 'bg-white border border-slate-100 text-slate-700 rounded-tl-none'
                  }`}>
                    <div className={`font-bold text-[9px] mb-1.5 ${msg.role === 'user' ? 'text-blue-200' : 'text-blue-600'}`}>
                      {msg.role === 'user' ? 'EMPLOYEE' : 'AI ORCHESTRATOR'}
                    </div>
                    <div className="space-y-1">{renderMarkdown(msg.content)}</div>
                  </div>
                  
                  {/* Collapsible log trace */}
                  {msg.agentLogs && msg.agentLogs.length > 0 && (
                    <details className="w-[90%] mt-2 bg-white rounded-xl border border-slate-100 p-3 shadow-sm">
                      <summary className="text-[10px] text-blue-600 cursor-pointer font-bold select-none hover:text-blue-500 transition-colors uppercase tracking-wider flex items-center justify-between">
                        <span>Multi-Agent Execution Logs ({msg.agentLogs.length})</span>
                        <RotateCw className="w-3.5 h-3.5 animate-spin [animation-duration:15s]" />
                      </summary>
                      <div className="mt-3 space-y-3 border-t border-slate-100 pt-3 font-mono text-[10px] text-slate-500">
                        {msg.agentLogs.map((log, lIdx) => (
                          <div key={lIdx} className="bg-slate-50 p-2.5 rounded-lg border border-slate-100">
                            <div className="flex justify-between items-center text-blue-600 font-bold mb-1">
                              <span>🤖 {log.agent}</span>
                            </div>
                            <div className="text-slate-400 mb-0.5">Input: <span className="text-slate-655">{log.input}</span></div>
                            <div className="text-slate-400">Output: <span className="text-slate-700 font-sans">{log.output}</span></div>
                          </div>
                        ))}
                      </div>
                    </details>
                  )}
                </div>
              ))}
              {chatLoading && (
                <div className="flex items-center space-x-2.5 text-slate-400 p-2 text-xs">
                  <div className="w-1.5 h-1.5 bg-blue-600 rounded-full animate-bounce"></div>
                  <div className="w-1.5 h-1.5 bg-blue-600 rounded-full animate-bounce [animation-delay:0.2s]"></div>
                  <div className="w-1.5 h-1.5 bg-blue-600 rounded-full animate-bounce [animation-delay:0.4s]"></div>
                  <span className="text-[10px] uppercase font-bold text-slate-400">Agent orchestrator routing...</span>
                </div>
              )}
            </div>

            {/* Chat Send Form */}
            <form onSubmit={handleChatSubmit} className="p-4 bg-white border-t border-slate-100 flex gap-2">
              <input
                type="text"
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                placeholder="Assign tasks, complete, or ask AI..."
                className="flex-1 bg-slate-50 border border-slate-200 rounded-xl py-2.5 px-4 text-xs text-slate-800 placeholder-slate-400 focus:outline-none focus:border-blue-500 focus:bg-white transition-all"
              />
              <button
                type="submit"
                disabled={chatLoading}
                className="bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white rounded-xl p-3 flex items-center justify-center transition-all shadow-md shadow-blue-100"
              >
                <Send className="w-4 h-4" />
              </button>
            </form>

          </div>
        </div>
      )}

      {/* Task Details Drawer Modal */}
      {selectedTask && (
        <div className="fixed inset-0 bg-slate-900/30 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-white w-full max-w-md rounded-2xl p-6 border border-slate-100 shadow-2xl relative">
            <button 
              onClick={() => setSelectedTask(null)}
              className="absolute top-5 right-5 text-slate-400 hover:text-slate-700 transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
            
            <div className="mb-4">
              <span className={`text-[10px] font-bold px-2.5 py-0.5 rounded-full uppercase tracking-wider mr-2 ${
                selectedTask.priority === 'high' ? 'bg-rose-50 text-rose-700' : 'bg-slate-100 text-slate-600'
              }`}>
                {selectedTask.priority} Priority
              </span>
              <span className="text-[10px] text-slate-400 font-mono">Task ID: {selectedTask.id}</span>
            </div>
            
            <h3 className="text-base font-bold text-slate-900 mb-2">{selectedTask.title}</h3>
            <p className="text-xs text-slate-500 leading-relaxed mb-4 whitespace-pre-line">{selectedTask.description || 'No description entered.'}</p>
            
            <div className="bg-slate-50 border border-slate-100 p-4 rounded-xl space-y-2 text-xs mb-5">
              <div className="flex justify-between">
                <span className="text-slate-400 font-medium">Status:</span>
                <span className="font-bold">{selectedTask.status}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400 font-medium">Assigned Employee:</span>
                <span className="text-slate-800 font-bold">{selectedTask.assignee ? selectedTask.assignee.name : 'Unassigned'}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400 font-medium">Due Deadline:</span>
                <span className="text-slate-800 font-bold">
                  {selectedTask.deadline ? new Date(selectedTask.deadline).toLocaleString() : 'None'}
                </span>
              </div>
            </div>

            <div className="flex space-x-2">
              {selectedTask.status !== 'completed' && (
                <button
                  onClick={() => { handleCompleteTask(selectedTask.id); }}
                  className="flex-1 bg-green-600 hover:bg-green-500 text-white font-bold text-xs py-2.5 rounded-xl transition-colors flex items-center justify-center space-x-1.5"
                >
                  <Check className="w-4 h-4" />
                  <span>Mark Completed</span>
                </button>
              )}
              <button
                onClick={() => setSelectedTask(null)}
                className="flex-1 bg-slate-100 hover:bg-slate-200 text-slate-700 font-bold text-xs py-2.5 rounded-xl transition-colors"
              >
                Close Details
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Task Creation Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 bg-slate-900/30 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <form onSubmit={handleCreateTask} className="bg-white w-full max-w-md rounded-2xl p-6 border border-slate-100 shadow-2xl relative space-y-4">
            <button 
              type="button"
              onClick={() => setShowCreateModal(false)}
              className="absolute top-5 right-5 text-slate-400 hover:text-slate-700 transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
            
            <h3 className="text-base font-bold text-slate-900 flex items-center space-x-2 border-b border-slate-100 pb-3">
              <FilePlus2 className="w-5 h-5 text-blue-600" />
              <span>Create New Task</span>
            </h3>
            
            <div className="space-y-1.5">
              <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Task Title *</label>
              <input
                type="text"
                required
                value={newTaskForm.title}
                onChange={(e) => setNewTaskForm(prev => ({ ...prev, title: e.target.value }))}
                placeholder="Enter task title"
                className="w-full bg-slate-50 border border-slate-200 rounded-xl py-2.5 px-4 text-xs text-slate-800 focus:outline-none focus:border-blue-500 focus:bg-white transition-all"
              />
            </div>

            <div className="space-y-1.5">
              <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Description</label>
              <textarea
                value={newTaskForm.description}
                onChange={(e) => setNewTaskForm(prev => ({ ...prev, description: e.target.value }))}
                placeholder="Enter description details"
                rows="3"
                className="w-full bg-slate-50 border border-slate-200 rounded-xl py-2.5 px-4 text-xs text-slate-800 focus:outline-none focus:border-blue-500 focus:bg-white resize-none transition-all"
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Priority</label>
                <select
                  value={newTaskForm.priority}
                  onChange={(e) => setNewTaskForm(prev => ({ ...prev, priority: e.target.value }))}
                  className="w-full bg-slate-50 border border-slate-200 rounded-xl py-2 px-3.5 text-xs text-slate-800 focus:outline-none"
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                </select>
              </div>

              <div className="space-y-1.5">
                <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Assignee</label>
                <select
                  value={newTaskForm.assigned_to}
                  onChange={(e) => setNewTaskForm(prev => ({ ...prev, assigned_to: e.target.value }))}
                  className="w-full bg-slate-50 border border-slate-200 rounded-xl py-2 px-3.5 text-xs text-slate-800 focus:outline-none"
                >
                  <option value="">Unassigned</option>
                  {users.map(u => (
                    <option key={u.id} value={u.id}>{u.name}</option>
                  ))}
                </select>
              </div>
            </div>

            <div className="space-y-1.5">
              <label className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Due Date & Time</label>
              <input
                type="datetime-local"
                value={newTaskForm.deadline}
                onChange={(e) => setNewTaskForm(prev => ({ ...prev, deadline: e.target.value }))}
                className="w-full bg-slate-50 border border-slate-200 rounded-xl py-2.5 px-3 text-xs text-slate-700 focus:outline-none focus:border-blue-500 focus:bg-white transition-all"
              />
            </div>

            <div className="flex space-x-2 pt-2">
              <button
                type="submit"
                className="flex-1 bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs py-2.5 rounded-xl shadow-md shadow-blue-100 transition-colors"
              >
                Add Task
              </button>
              <button
                type="button"
                onClick={() => setShowCreateModal(false)}
                className="flex-1 bg-slate-100 hover:bg-slate-200 text-slate-700 font-bold text-xs py-2.5 rounded-xl transition-colors"
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}
      
    </div>
  );
}
