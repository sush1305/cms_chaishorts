import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useNavigate, useParams } from 'react-router-dom';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '../components/ui/dialog';
import { toast } from 'sonner';
import { ArrowLeft, Plus, Edit, Trash2, Upload } from 'lucide-react';

const ProgramDetail = () => {
  const { api, user } = useAuth();
  const navigate = useNavigate();
  const { id } = useParams();
  const [program, setProgram] = useState(null);
  const [terms, setTerms] = useState([]);
  const [allTopics, setAllTopics] = useState([]);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState(false);
  const [editData, setEditData] = useState({});
  const [newTerm, setNewTerm] = useState({ term_number: '', title: '' });
  const [showTermDialog, setShowTermDialog] = useState(false);
  const [uploadingAsset, setUploadingAsset] = useState(false);

  useEffect(() => {
    if (id !== 'new') {
      loadData();
    } else {
      setLoading(false);
      setEditing(true);
      setEditData({
        title: '',
        description: '',
        language_primary: 'en',
        languages_available: ['en'],
        topic_ids: []
      });
    }
  }, [id]);

  const loadData = async () => {
    try {
      const [programRes, termsRes, topicsRes] = await Promise.all([
        api.get(`/programs/${id}`),
        api.get(`/programs/${id}/terms`),
        api.get('/topics')
      ]);
      setProgram(programRes.data);
      setTerms(termsRes.data);
      setAllTopics(topicsRes.data);
      setEditData({
        title: programRes.data.title,
        description: programRes.data.description || '',
        language_primary: programRes.data.language_primary,
        languages_available: programRes.data.languages_available,
        topic_ids: programRes.data.topics.map(t => t.id)
      });
    } catch (error) {
      toast.error('Failed to load program');
      navigate('/programs');
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async () => {
    try {
      if (id === 'new') {
        const res = await api.post('/programs', editData);
        toast.success('Program created successfully');
        navigate(`/programs/${res.data.id}`);
      } else {
        await api.patch(`/programs/${id}`, editData);
        toast.success('Program updated successfully');
        setEditing(false);
        loadData();
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to save program');
    }
  };

  const handleCreateTerm = async () => {
    if (!newTerm.term_number || !newTerm.title) {
      toast.error('Please fill all fields');
      return;
    }
    try {
      await api.post('/terms', {
        program_id: id,
        term_number: parseInt(newTerm.term_number),
        title: newTerm.title
      });
      toast.success('Term created successfully');
      setShowTermDialog(false);
      setNewTerm({ term_number: '', title: '' });
      loadData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to create term');
    }
  };

  const handleUploadAsset = async (file, language, variant) => {
    setUploadingAsset(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const uploadRes = await api.post('/upload', formData);
      await api.post(`/programs/${id}/assets`, {
        language,
        variant,
        url: uploadRes.data.url,
        asset_type: 'poster'
      });
      toast.success('Asset uploaded successfully');
      loadData();
    } catch (error) {
      toast.error('Failed to upload asset');
    } finally {
      setUploadingAsset(false);
    }
  };

  const canEdit = user?.role === 'admin' || user?.role === 'editor';

  if (loading) {
    return <div className="container mx-auto px-4 py-8">Loading...</div>;
  }

  const getStatusColor = (status) => {
    switch (status) {
      case 'published': return 'bg-green-500';
      case 'draft': return 'bg-gray-500';
      case 'scheduled': return 'bg-yellow-500';
      case 'archived': return 'bg-red-500';
      default: return 'bg-blue-500';
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-indigo-50">
      <div className="border-b bg-white/80 backdrop-blur-sm sticky top-0 z-10">
        <div className="container mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Button variant="ghost" onClick={() => navigate('/programs')} data-testid="back-button">
              <ArrowLeft className="h-4 w-4" />
            </Button>
            <div>
              <h1 className="text-2xl font-bold">{id === 'new' ? 'Create Program' : program?.title}</h1>
              {program && (
                <Badge className={`mt-1 ${getStatusColor(program.status)}`} data-testid="program-status">
                  {program.status}
                </Badge>
              )}
            </div>
          </div>
          {canEdit && (
            <div className="flex gap-2">
              {!editing && id !== 'new' && (
                <Button onClick={() => setEditing(true)} data-testid="edit-program-button">
                  <Edit className="h-4 w-4 mr-2" />
                  Edit
                </Button>
              )}
              {editing && (
                <>
                  <Button variant="outline" onClick={() => setEditing(false)}>Cancel</Button>
                  <Button onClick={handleSave} data-testid="save-program-button">Save</Button>
                </>
              )}
            </div>
          )}
        </div>
      </div>

      <div className="container mx-auto px-4 py-8">
        <Tabs defaultValue="details" className="space-y-6">
          <TabsList>
            <TabsTrigger value="details" data-testid="details-tab">Details</TabsTrigger>
            {id !== 'new' && <TabsTrigger value="terms" data-testid="terms-tab">Terms & Lessons</TabsTrigger>}
            {id !== 'new' && <TabsTrigger value="assets" data-testid="assets-tab">Assets</TabsTrigger>}
          </TabsList>

          <TabsContent value="details">
            <Card>
              <CardHeader>
                <CardTitle>Program Information</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div>
                  <Label htmlFor="title">Title</Label>
                  <Input
                    id="title"
                    value={editData.title}
                    onChange={(e) => setEditData({ ...editData, title: e.target.value })}
                    disabled={!editing}
                    data-testid="program-title-input"
                  />
                </div>
                <div>
                  <Label htmlFor="description">Description</Label>
                  <Textarea
                    id="description"
                    rows={4}
                    value={editData.description}
                    onChange={(e) => setEditData({ ...editData, description: e.target.value })}
                    disabled={!editing}
                    data-testid="program-description-input"
                  />
                </div>
                <div>
                  <Label htmlFor="language_primary">Primary Language</Label>
                  <Input
                    id="language_primary"
                    value={editData.language_primary}
                    onChange={(e) => setEditData({ ...editData, language_primary: e.target.value })}
                    disabled={!editing}
                    placeholder="en"
                    data-testid="program-language-input"
                  />
                </div>
                <div>
                  <Label htmlFor="languages_available">Available Languages (comma-separated)</Label>
                  <Input
                    id="languages_available"
                    value={editData.languages_available?.join(', ')}
                    onChange={(e) => setEditData({ 
                      ...editData, 
                      languages_available: e.target.value.split(',').map(l => l.trim()).filter(Boolean)
                    })}
                    disabled={!editing}
                    placeholder="en, es, fr"
                    data-testid="program-languages-input"
                  />
                </div>
                {!editing && program && (
                  <div>
                    <Label>Topics</Label>
                    <div className="flex flex-wrap gap-2 mt-2">
                      {program.topics.map(topic => (
                        <Badge key={topic.id} variant="outline">{topic.name}</Badge>
                      ))}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {id !== 'new' && (
            <TabsContent value="terms">
              <div className="space-y-6">
                <div className="flex justify-between items-center">
                  <h2 className="text-xl font-semibold">Terms</h2>
                  {canEdit && (
                    <Dialog open={showTermDialog} onOpenChange={setShowTermDialog}>
                      <DialogTrigger asChild>
                        <Button data-testid="create-term-button">
                          <Plus className="h-4 w-4 mr-2" />
                          Add Term
                        </Button>
                      </DialogTrigger>
                      <DialogContent>
                        <DialogHeader>
                          <DialogTitle>Create New Term</DialogTitle>
                        </DialogHeader>
                        <div className="space-y-4">
                          <div>
                            <Label htmlFor="term_number">Term Number</Label>
                            <Input
                              id="term_number"
                              type="number"
                              value={newTerm.term_number}
                              onChange={(e) => setNewTerm({ ...newTerm, term_number: e.target.value })}
                              data-testid="term-number-input"
                            />
                          </div>
                          <div>
                            <Label htmlFor="term_title">Title</Label>
                            <Input
                              id="term_title"
                              value={newTerm.title}
                              onChange={(e) => setNewTerm({ ...newTerm, title: e.target.value })}
                              data-testid="term-title-input"
                            />
                          </div>
                          <Button onClick={handleCreateTerm} className="w-full" data-testid="save-term-button">
                            Create Term
                          </Button>
                        </div>
                      </DialogContent>
                    </Dialog>
                  )}
                </div>

                {terms.length === 0 ? (
                  <Card>
                    <CardContent className="py-12 text-center text-muted-foreground">
                      No terms created yet
                    </CardContent>
                  </Card>
                ) : (
                  <div className="space-y-4">
                    {terms.map(term => (
                      <TermCard key={term.id} term={term} canEdit={canEdit} />
                    ))}
                  </div>
                )}
              </div>
            </TabsContent>
          )}

          {id !== 'new' && (
            <TabsContent value="assets">
              <Card>
                <CardHeader>
                  <CardTitle>Program Assets</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {program?.assets.map(asset => (
                      <div key={asset.id} className="border rounded-lg p-4">
                        <p className="text-sm font-medium">Language: {asset.language}</p>
                        <p className="text-sm text-muted-foreground">Variant: {asset.variant}</p>
                        <p className="text-sm text-blue-600 break-all">{asset.url}</p>
                      </div>
                    ))}
                  </div>
                  {program?.assets.length === 0 && (
                    <p className="text-muted-foreground text-center py-8">No assets uploaded yet</p>
                  )}
                </CardContent>
              </Card>
            </TabsContent>
          )}
        </Tabs>
      </div>
    </div>
  );
};

const TermCard = ({ term, canEdit }) => {
  const { api } = useAuth();
  const navigate = useNavigate();
  const [lessons, setLessons] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadLessons();
  }, [term.id]);

  const loadLessons = async () => {
    try {
      const res = await api.get(`/terms/${term.id}/lessons`);
      setLessons(res.data);
    } catch (error) {
      toast.error('Failed to load lessons');
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'published': return 'bg-green-500';
      case 'draft': return 'bg-gray-500';
      case 'scheduled': return 'bg-yellow-500';
      case 'archived': return 'bg-red-500';
      default: return 'bg-blue-500';
    }
  };

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>Term {term.term_number}: {term.title}</CardTitle>
          {canEdit && (
            <Button
              size="sm"
              onClick={() => navigate(`/lessons/new?term_id=${term.id}`)}
              data-testid={`create-lesson-button-${term.id}`}
            >
              <Plus className="h-4 w-4 mr-2" />
              Add Lesson
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent>
        {loading ? (
          <p className="text-muted-foreground">Loading lessons...</p>
        ) : lessons.length === 0 ? (
          <p className="text-muted-foreground">No lessons yet</p>
        ) : (
          <div className="space-y-2">
            {lessons.map(lesson => (
              <div
                key={lesson.id}
                className="flex items-center justify-between p-3 border rounded-lg hover:bg-accent cursor-pointer transition-colors"
                onClick={() => navigate(`/lessons/${lesson.id}`)}
                data-testid={`lesson-item-${lesson.id}`}
              >
                <div className="flex-1">
                  <div className="flex items-center gap-2">
                    <span className="font-medium">Lesson {lesson.lesson_number}: {lesson.title}</span>
                    <Badge className={`${getStatusColor(lesson.status)} text-xs`}>
                      {lesson.status}
                    </Badge>
                    {lesson.is_paid && <Badge variant="outline" className="text-xs">Paid</Badge>}
                  </div>
                  <p className="text-sm text-muted-foreground">
                    {lesson.content_type === 'video' ? `Video • ${Math.floor(lesson.duration_ms / 60000)} min` : 'Article'}
                  </p>
                </div>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
};

export default ProgramDetail;
