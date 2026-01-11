import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useNavigate } from 'react-router-dom';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import { Plus, LogOut, Filter } from 'lucide-react';

const ProgramsList = () => {
  const { api, logout, user } = useAuth();
  const navigate = useNavigate();
  const [programs, setPrograms] = useState([]);
  const [topics, setTopics] = useState([]);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({ status: '', language: '', topic_id: '' });

  useEffect(() => {
    loadData();
  }, [filters]);

  const loadData = async () => {
    try {
      const [programsRes, topicsRes] = await Promise.all([
        api.get('/programs', { params: filters }),
        api.get('/topics')
      ]);
      setPrograms(programsRes.data);
      setTopics(topicsRes.data);
    } catch (error) {
      toast.error('Failed to load programs');
    } finally {
      setLoading(false);
    }
  };

  const canEdit = user?.role === 'admin' || user?.role === 'editor';

  const getStatusColor = (status) => {
    switch (status) {
      case 'published': return 'bg-green-500';
      case 'draft': return 'bg-gray-500';
      case 'archived': return 'bg-red-500';
      default: return 'bg-blue-500';
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">
      <div className="border-b bg-white/80 backdrop-blur-sm sticky top-0 z-10">
        <div className="container mx-auto px-4 py-4 flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent">Programs</h1>
            <p className="text-sm text-muted-foreground mt-1">Manage educational programs</p>
          </div>
          <div className="flex items-center gap-3">
            <Badge variant="outline" className="text-sm">{user?.role}</Badge>
            <Button variant="outline" size="sm" onClick={logout} data-testid="logout-button">
              <LogOut className="h-4 w-4 mr-2" />
              Logout
            </Button>
          </div>
        </div>
      </div>

      <div className="container mx-auto px-4 py-8">
        <div className="flex flex-col lg:flex-row gap-4 mb-6">
          <div className="flex-1 flex gap-3">
            <Select value={filters.status || "all"} onValueChange={(value) => setFilters({ ...filters, status: value === "all" ? "" : value })}>
              <SelectTrigger className="w-[180px]" data-testid="status-filter">
                <SelectValue placeholder="All Status" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Status</SelectItem>
                <SelectItem value="draft">Draft</SelectItem>
                <SelectItem value="published">Published</SelectItem>
                <SelectItem value="archived">Archived</SelectItem>
              </SelectContent>
            </Select>

            <Input
              placeholder="Filter by language (en, es, fr...)"
              value={filters.language}
              onChange={(e) => setFilters({ ...filters, language: e.target.value })}
              className="w-[200px]"
              data-testid="language-filter"
            />

            <Select value={filters.topic_id} onValueChange={(value) => setFilters({ ...filters, topic_id: value })}>
              <SelectTrigger className="w-[180px]" data-testid="topic-filter">
                <SelectValue placeholder="All Topics" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="">All Topics</SelectItem>
                {topics.map(topic => (
                  <SelectItem key={topic.id} value={topic.id}>{topic.name}</SelectItem>
                ))}
              </SelectContent>
            </Select>

            {(filters.status || filters.language || filters.topic_id) && (
              <Button variant="outline" onClick={() => setFilters({ status: '', language: '', topic_id: '' })} data-testid="clear-filters">
                Clear Filters
              </Button>
            )}
          </div>

          {canEdit && (
            <Button onClick={() => navigate('/programs/new')} data-testid="create-program-button">
              <Plus className="h-4 w-4 mr-2" />
              Create Program
            </Button>
          )}
        </div>

        {loading ? (
          <div className="text-center py-12">Loading programs...</div>
        ) : programs.length === 0 ? (
          <Card>
            <CardContent className="py-12 text-center">
              <p className="text-muted-foreground">No programs found</p>
            </CardContent>
          </Card>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {programs.map(program => (
              <Card
                key={program.id}
                className="cursor-pointer hover:shadow-lg transition-all duration-300 hover:scale-105 border-0 overflow-hidden"
                onClick={() => navigate(`/programs/${program.id}`)}
                data-testid={`program-card-${program.id}`}
              >
                {program.assets.length > 0 && (
                  <div className="h-48 bg-gradient-to-br from-blue-400 to-indigo-500 relative overflow-hidden">
                    <div className="absolute inset-0 bg-black/20 flex items-center justify-center">
                      <div className="text-white text-6xl font-bold opacity-30">
                        {program.title.charAt(0)}
                      </div>
                    </div>
                  </div>
                )}
                <CardHeader>
                  <div className="flex items-start justify-between gap-2 mb-2">
                    <CardTitle className="text-xl line-clamp-2">{program.title}</CardTitle>
                    <Badge className={getStatusColor(program.status)} data-testid={`program-status-${program.id}`}>
                      {program.status}
                    </Badge>
                  </div>
                  <CardDescription className="line-clamp-2">{program.description}</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="flex flex-wrap gap-2 mb-3">
                    {program.topics.slice(0, 3).map(topic => (
                      <Badge key={topic.id} variant="outline" className="text-xs">
                        {topic.name}
                      </Badge>
                    ))}
                  </div>
                  <div className="flex items-center justify-between text-sm text-muted-foreground">
                    <span>Primary: {program.language_primary.toUpperCase()}</span>
                    <span>{program.languages_available.length} languages</span>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default ProgramsList;
