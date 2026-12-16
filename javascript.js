require('dotenv').config();
const express = require('express');
const nodemailer = require('nodemailer');
const cron = require('node-cron');
const path = require('path');

const app = express();
app.use(express.json());
app.use(express.static('public'));

// Настройка SMTP (Gmail)
const transporter = nodemailer.createTransport({
  service: 'gmail',
  auth: {
    user: process.env.EMAIL_USER,
    pass: process.env.EMAIL_PASS
  }
});

// Хранилище напоминаний (в памяти, можно заменить на БД)
let reminders = [];

// API: добавить напоминание
app.post('/api/reminders', (req, res) => {
  const { date, time, title, text, email } = req.body;
  const reminder = {
    id: Date.now(),
    date,
    time: time || '09:00',
    title,
    text,
    email,
    sent: false
  };
  reminders.push(reminder);
  res.json({ success: true, reminder });
});

// API: получить все напоминания
app.get('/api/reminders', (req, res) => {
  res.json(reminders);
});

// API: удалить напоминание
app.delete('/api/reminders/:id', (req, res) => {
  reminders = reminders.filter(r => r.id !== parseInt(req.params.id));
  res.json({ success: true });
});

// Cron: проверка напоминаний каждый час
cron.schedule('0 * * * *', async () => {
  const now = new Date();
  const today = now.toISOString().split('T')[0];
  const currentTime = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`;

  console.log(`Checking reminders at ${currentTime} on ${today}`);

  for (const reminder of reminders) {
    if (reminder.date === today && reminder.time === currentTime && !reminder.sent) {
      try {
        await transporter.sendMail({
          from: process.env.EMAIL_USER,
          to: reminder.email,
          subject: `📅 Напоминание: ${reminder.title}`,
          text: `Дата: ${reminder.date}\nВремя: ${reminder.time}\n\n${reminder.text}`
        });
        reminder.sent = true;
        console.log(`Sent reminder: ${reminder.title}`);
      } catch (error) {
        console.error('Email error:', error);
      }
    }
  }
});

const PORT = process.env.PORT || 3000;
app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});