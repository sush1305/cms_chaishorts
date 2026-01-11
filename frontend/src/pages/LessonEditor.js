import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '../components/ui/dialog';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { toast } from 'sonner';
import { ArrowLeft, Save, Calendar, Archive, CheckCircle } from 'lucide-react';

const LessonEditor = () => {
  const { api, user } = useAuth();
  const navigate = useNavigate();
  const { id } = useParams();
  const [searchParams] = useSearchParams();
  const termId = searchParams.get('term_id');

  const [lesson, setLesson] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [editData, setEditData] = useState({});
  const [showScheduleDialog, setShowScheduleDialog] = useState(false);
  const [scheduleDate, setScheduleDate] = useState('');

  useEffect(() => {
    if (id !== 'new') {
      loadLesson();
    } else {
      setLoading(false);
      setEditData({
        term_id: termId,
        lesson_number: '',
        title: '',
        content_type: 'video',
        duration_ms: '',
        is_paid: false,
        content_language_primary: 'en',
        content_languages_available: ['en'],
        content_urls_by_language: {},
        subtitle_languages: [],
        subtitle_urls_by_language: {}
      });
    }
  }, [id]);

  const loadLesson = async () => {
    try {
      const res = await api.get(`/lessons/${id}`);
      setLesson(res.data);
      setEditData({
        title: res.data.title,
        content_type: res.data.content_type,
        duration_ms: res.data.duration_ms || '',
        is_paid: res.data.is_paid,
        content_language_primary: res.data.content_language_primary,
        content_languages_available: res.data.content_languages_available,
        content_urls_by_language: res.data.content_urls_by_language || {},
        subtitle_languages: res.data.subtitle_languages || [],
        subtitle_urls_by_language: res.data.subtitle_urls_by_language || {}
      });
    } catch (error) {
      toast.error('Failed to load lesson');
      navigate(-1);
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      const payload = {
        ...editData,
        duration_ms: editData.duration_ms ? parseInt(editData.duration_ms) : null
      };

      if (id === 'new') {
        payload.term_id = termId;
        payload.lesson_number = parseInt(editData.lesson_number);
        const res = await api.post('/lessons', payload);
        toast.success('Lesson created successfully');
        navigate(`/lessons/${res.data.id}`);
      } else {
        await api.patch(`/lessons/${id}`, payload);
        toast.success('Lesson updated successfully');
        loadLesson();
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to save lesson');
    } finally {
      setSaving(false);
    }
  };

  const handlePublish = async () => {
    try {
      await api.post(`/lessons/${id}/publish`);
      toast.success('Lesson published successfully');
      loadLesson();
    } catch (error) {
      toast.error('Failed to publish lesson');
    }
  };

  const handleSchedule = async () => {
    if (!scheduleDate) {
      toast.error('Please select a date and time');
      return;
    }
    try {
      await api.post(`/lessons/${id}/schedule`, null, {
        params: { publish_at: new Date(scheduleDate).toISOString() }
      });
      toast.success('Lesson scheduled successfully');
      setShowScheduleDialog(false);
      loadLesson();
    } catch (error) {
      toast.error('Failed to schedule lesson');
    }
  };

  const handleArchive = async () => {
    try {
      await api.post(`/lessons/${id}/archive`);
      toast.success('Lesson archived successfully');
      loadLesson();
    } catch (error) {
      toast.error('Failed to archive lesson');
    }
  };

  const addContentUrl = (language, url) => {
    setEditData({
      ...editData,
      content_urls_by_language: {
        ...editData.content_urls_by_language,
        [language]: url
      }
    });
  };

  const addSubtitleUrl = (language, url) => {
    setEditData({
      ...editData,
      subtitle_urls_by_language: {
        ...editData.subtitle_urls_by_language,
        [language]: url
      }
    });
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
            <Button variant="ghost" onClick={() => navigate(-1)} data-testid="back-button">
              <ArrowLeft className="h-4 w-4" />
            </Button>
            <div>
              <h1 className="text-2xl font-bold">{id === 'new' ? 'Create Lesson' : lesson?.title}</h1>
              {lesson && (
                <Badge className={`mt-1 ${getStatusColor(lesson.status)}`} data-testid="lesson-status">
                  {lesson.status}
                </Badge>
              )}
            </div>
          </div>
          {canEdit && (
            <div className="flex gap-2">
              <Button onClick={handleSave} disabled={saving} data-testid="save-lesson-button">
                <Save className="h-4 w-4 mr-2" />
                {saving ? 'Saving...' : 'Save'}
              </Button>
              {id !== 'new' && lesson?.status === 'draft' && (
                <>
                  <Button onClick={handlePublish} variant="default" data-testid="publish-button">
                    <CheckCircle className="h-4 w-4 mr-2" />
                    Publish Now
                  </Button>
                  <Dialog open={showScheduleDialog} onOpenChange={setShowScheduleDialog}>
                    <DialogTrigger asChild>
                      <Button variant="outline" data-testid="schedule-button">
                        <Calendar className="h-4 w-4 mr-2" />
                        Schedule
                      </Button>
                    </DialogTrigger>
                    <DialogContent>
                      <DialogHeader>
                        <DialogTitle>Schedule Lesson</DialogTitle>
                      </DialogHeader>
                      <div className="space-y-4">
                        <div>
                          <Label htmlFor="schedule_date">Publish Date & Time</Label>
                          <Input
                            id="schedule_date"
                            type="datetime-local"
                            value={scheduleDate}
                            onChange={(e) => setScheduleDate(e.target.value)}
                            data-testid="schedule-date-input"
                          />
                        </div>
                        <Button onClick={handleSchedule} className="w-full" data-testid="confirm-schedule-button">
                          Schedule Lesson
                        </Button>
                      </div>
                    </DialogContent>
                  </Dialog>
                </>
              )}
              {id !== 'new' && lesson?.status === 'published' && (
                <Button onClick={handleArchive} variant="destructive" data-testid="archive-button">
                  <Archive className="h-4 w-4 mr-2" />
                  Archive
                </Button>
              )}
            </div>
          )}
        </div>
      </div>

      <div className="container mx-auto px-4 py-8">
        <Tabs defaultValue="basic" className="space-y-6">
          <TabsList>
            <TabsTrigger value="basic" data-testid="basic-tab">Basic Info</TabsTrigger>
            <TabsTrigger value="content" data-testid="content-tab">Content URLs</TabsTrigger>
            <TabsTrigger value="subtitles" data-testid="subtitles-tab">Subtitles</TabsTrigger>
            {id !== 'new' && <TabsTrigger value="assets" data-testid="assets-tab">Thumbnails</TabsTrigger>}
          </TabsList>

          <TabsContent value="basic">
            <Card>
              <CardHeader>
                <CardTitle>Lesson Information</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {id === 'new' && (
                  <div>
                    <Label htmlFor="lesson_number">Lesson Number</Label>
                    <Input
                      id="lesson_number"
                      type="number"
                      value={editData.lesson_number}
                      onChange={(e) => setEditData({ ...editData, lesson_number: e.target.value })}
                      data-testid="lesson-number-input"
                    />
                  </div>
                )}
                <div>
                  <Label htmlFor="title">Title</Label>
                  <Input
                    id="title"
                    value={editData.title}
                    onChange={(e) => setEditData({ ...editData, title: e.target.value })}
                    data-testid="lesson-title-input"
                  />
                </div>
                <div>
                  <Label htmlFor="content_type">Content Type</Label>
                  <Select value={editData.content_type} onValueChange={(value) => setEditData({ ...editData, content_type: value })}>
                    <SelectTrigger id="content_type" data-testid="content-type-select">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="video">Video</SelectItem>
                      <SelectItem value="article">Article</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                {editData.content_type === 'video' && (
                  <div>
                    <Label htmlFor="duration">Duration (milliseconds)</Label>
                    <Input
                      id="duration"
                      type="number"
                      value={editData.duration_ms}
                      onChange={(e) => setEditData({ ...editData, duration_ms: e.target.value })}
                      placeholder="600000 (10 minutes)"
                      data-testid="duration-input"
                    />
                  </div>
                )}
                <div className="flex items-center gap-2">
                  <input
                    type="checkbox"
                    id="is_paid"
                    checked={editData.is_paid}
                    onChange={(e) => setEditData({ ...editData, is_paid: e.target.checked })}
                    className="rounded"
                    data-testid="is-paid-checkbox"
                  />
                  <Label htmlFor="is_paid">Paid Content</Label>
                </div>
                <div>
                  <Label htmlFor="primary_language">Primary Language</Label>
                  <Input
                    id="primary_language"
                    value={editData.content_language_primary}
                    onChange={(e) => setEditData({ ...editData, content_language_primary: e.target.value })}
                    placeholder="en"
                    data-testid="primary-language-input"
                  />
                </div>
                <div>
                  <Label htmlFor="available_languages">Available Languages (comma-separated)</Label>
                  <Input
                    id="available_languages"
                    value={editData.content_languages_available?.join(', ')}
                    onChange={(e) => setEditData({ 
                      ...editData, 
                      content_languages_available: e.target.value.split(',').map(l => l.trim()).filter(Boolean)
                    })}
                    placeholder="en, es, fr"
                    data-testid="available-languages-input"
                  />
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="content">
            <Card>
              <CardHeader>
                <CardTitle>Content URLs by Language</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {editData.content_languages_available?.map(lang => (
                  <div key={lang}>
                    <Label htmlFor={`content-${lang}`}>Content URL ({lang.toUpperCase()})</Label>
                    <Input
                      id={`content-${lang}`}
                      value={editData.content_urls_by_language?.[lang] || ''}
                      onChange={(e) => addContentUrl(lang, e.target.value)}
                      placeholder={`https://example.com/lesson-${lang}.mp4`}
                      data-testid={`content-url-${lang}`}
                    />
                  </div>
                ))}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="subtitles">
            <Card>
              <CardHeader>
                <CardTitle>Subtitle Configuration</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div>
                  <Label htmlFor="subtitle_languages">Subtitle Languages (comma-separated)</Label>
                  <Input
                    id="subtitle_languages"
                    value={editData.subtitle_languages?.join(', ')}
                    onChange={(e) => setEditData({ 
                      ...editData, 
                      subtitle_languages: e.target.value.split(',').map(l => l.trim()).filter(Boolean)
                    })}
                    placeholder="en, es, fr"
                    data-testid="subtitle-languages-input"
                  />
                </div>
                {editData.subtitle_languages?.map(lang => (
                  <div key={lang}>
                    <Label htmlFor={`subtitle-${lang}`}>Subtitle URL ({lang.toUpperCase()})</Label>
                    <Input
                      id={`subtitle-${lang}`}
                      value={editData.subtitle_urls_by_language?.[lang] || ''}
                      onChange={(e) => addSubtitleUrl(lang, e.target.value)}
                      placeholder={`https://example.com/subtitles-${lang}.vtt`}
                      data-testid={`subtitle-url-${lang}`}
                    />
                  </div>
                ))}
              </CardContent>
            </Card>
          </TabsContent>

          {id !== 'new' && (
            <TabsContent value="assets">
              <Card>
                <CardHeader>
                  <CardTitle>Lesson Thumbnails</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {lesson?.assets.map(asset => (
                      <div key={asset.id} className="border rounded-lg p-4">
                        <p className="text-sm font-medium">Language: {asset.language}</p>
                        <p className="text-sm text-muted-foreground">Variant: {asset.variant}</p>
                        <p className="text-sm text-blue-600 break-all">{asset.url}</p>
                      </div>
                    ))}
                  </div>
                  {lesson?.assets.length === 0 && (
                    <p className="text-muted-foreground text-center py-8">No thumbnails uploaded yet</p>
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

export default LessonEditor;
