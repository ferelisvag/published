/* Η εφαρμογή μετακόμισε στο ../veagle-survival-book/. Όποιος είχε κρατήσει αντίγραφο χωρίς internet
   θα έβλεπε για πάντα την παλιά σελίδα: εδώ το παλιό αντίγραφο αποσύρεται και ανοίγει η νέα διεύθυνση. */
self.addEventListener('install', function () { self.skipWaiting(); });
self.addEventListener('activate', function (e) {
  e.waitUntil(self.registration.unregister().then(function () { return self.clients.matchAll({ type: 'window' }); })
    .then(function (list) { list.forEach(function (c) { c.navigate(c.url); }); }));
});
