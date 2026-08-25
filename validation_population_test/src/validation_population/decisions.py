"""Explicit outcomes of the visual evidence-page audit.

Membership in each collection is a per-sample human decision.  There is
deliberately no fallback/default transformation: an unlisted reviewed sample
causes registry construction to fail closed.
"""

PRINTED_TO_PDF_ZERO_BASED = {
    'mmlb-0873-d02fd8f6ca', 'mmlb-0818-7eee2d4196', 'mmlb-0109-48bf1497e9',
    'mmlb-0953-e3c42cfd79', 'mmlb-0159-521aad4a20', 'mmlb-0269-b59218e9b1',
    'mmlb-0633-50f7327edf', 'mmlb-0731-e51cfec2e7', 'mmlb-1043-40401fbdc6',
    'mmlb-0900-156fb58a65', 'mmlb-0422-571ec5dc38', 'mmlb-0550-f8cc9674b1',
    'mmlb-0807-03be6e998a', 'mmlb-0516-5d6b552eaa', 'mmlb-0012-f36a050b69',
    'mmlb-0986-186f06c6a2', 'mmlb-0857-f37f119b7c', 'mmlb-0878-e1d730e24a',
    'mmlb-0260-9683a4bf57', 'mmlb-0762-4957ac8c10', 'mmlb-0149-bed7dba260',
    'mmlb-0031-33b830ce57', 'mmlb-0625-fcb9eb0062', 'mmlb-0690-8692db1686',
    'mmlb-0896-61116c8b6e', 'mmlb-0841-2f8cd65bb9', 'mmlb-0626-73e24b9ce4',
    'mmlb-0010-1ebf48a284', 'mmlb-0862-4d263559a2', 'mmlb-0864-9dee4575b4',
    'mmlb-0183-709b60a4af', 'mmlb-0741-9c12e7ddf4', 'mmlb-1042-b3e7fba486',
    'mmlb-0545-23af7159da', 'mmlb-0517-cbfed8c897', 'mmlb-0255-c15e0a8759',
    'mmlb-0767-a1176a785f', 'mmlb-0513-1f88efea65', 'mmlb-0892-0db04749fb',
    'mmlb-1041-e9f4f22330', 'mmlb-0874-e08044b154', 'mmlb-0821-3c18d94f47',
    'mmlb-0259-7fa779f14f', 'mmlb-0105-76a3b58443', 'mmlb-1045-196b0da873',
    'mmlb-0955-51dea386cf', 'mmlb-0420-25784f618e', 'mmlb-0984-b8996e3346',
    'mmlb-0160-3fbf03494b', 'mmlb-0151-4f0559745b', 'mmlb-0265-65352687b3',
    'mmlb-0902-6e6ff61bc2', 'mmlb-0839-895707c924', 'mmlb-0810-9be987d0d6',
    'mmlb-0919-4f5c8974c7', 'mmlb-0686-ea678500df', 'mmlb-0280-2f712f1f7f',
    'mmlb-0106-d233ba10db', 'mmlb-0956-7290307437', 'mmlb-0157-737627b5d1',
    'mmlb-0270-9b6f34b804', 'mmlb-0630-f803c27797', 'mmlb-0735-1a1efb30e9',
    'mmlb-0905-487fd892e4', 'mmlb-0414-94c716d5dd', 'mmlb-0546-7fce6d09ac',
    'mmlb-0011-649b166c3b', 'mmlb-0982-120913ce4b', 'mmlb-0766-012db4d16f',
    'mmlb-0155-6a1e0d253f', 'mmlb-0030-443b8c2481', 'mmlb-0683-1e89718a7d',
    'mmlb-0894-772b0462c8', 'mmlb-0837-2b7418efd2', 'mmlb-0872-51317b4e4d',
    'mmlb-0819-4b3966b728', 'mmlb-0277-71e7cc6245', 'mmlb-0108-7b5ae357ec',
    'mmlb-0951-46be53f8db', 'mmlb-0158-58e626b11d', 'mmlb-0267-68dc1d4ca3',
    'mmlb-0628-31f618c988', 'mmlb-0729-9cde371a3b', 'mmlb-0901-2495ac7b2c',
    'mmlb-0413-f2ae94ddad', 'mmlb-0547-d94b321aa2', 'mmlb-0813-60c8ea6936',
    'mmlb-0515-71bb11e295', 'mmlb-0007-d05a43a7ad', 'mmlb-0981-79285d61b7',
    'mmlb-0788-78210895e8', 'mmlb-0856-00bcbb634e', 'mmlb-0881-b69e0a07bf',
    'mmlb-0769-cff13433dc', 'mmlb-0152-a812221bb9', 'mmlb-0028-57192d57ce',
    'mmlb-0622-6f8031cbd2', 'mmlb-0689-6c4b023c39', 'mmlb-0898-b4dbadd5df',
    'mmlb-0838-ce21f4c852', 'mmlb-0814-7c9e8a97ca', 'mmlb-0272-00690f8405',
    'mmlb-0110-d620bd236d', 'mmlb-0957-59258dd2b8', 'mmlb-0632-8be8533249',
    'mmlb-0732-aaf8c13763', 'mmlb-1044-6bb9298ec5', 'mmlb-0903-1444437209',
    'mmlb-0423-450cb64a89', 'mmlb-0549-df23d7e653', 'mmlb-0511-56861e4a71',
    'mmlb-0983-88e4b337fb', 'mmlb-0921-ba8cce92a6', 'mmlb-0858-18fc3d03a7',
    'mmlb-0879-9b610a6f2c', 'mmlb-0253-6e7dccc1a5', 'mmlb-0765-29e441c9f3',
    'mmlb-0032-f45638114b', 'mmlb-0684-2e48b4cf9d', 'mmlb-0897-413414bd41',
    'mmlb-0843-30bb0c733f', 'mmlb-0181-747b1bd48b', 'mmlb-0820-47bb060278',
    'mmlb-0274-fc3e1a8c1f', 'mmlb-0631-3f79c26f78', 'mmlb-0733-a6f7fdb170',
    'mmlb-1050-f3958dd2b5', 'mmlb-0412-f6e9e2d7ec', 'mmlb-0514-2825d5f656',
    'mmlb-0861-8b5d87ecd5', 'mmlb-0876-cda9cc196d', 'mmlb-0264-5dc6e76ba2',
    'mmlb-0763-68c615d891', 'mmlb-0687-dbd6251f69', 'mmlb-0893-f8fe6bf40d',
}

UNCHANGED = {
    'mmlb-0179-12442232b6', 'mmlb-0869-d8239c24ef', 'mmlb-0816-305d2570de',
    'mmlb-0812-9147378e87', 'mmlb-0916-d02e2e139c', 'mmlb-0918-bc6d046999',
    'mmlb-0915-a4725cdd4a', 'mmlb-0880-c09499b320', 'mmlb-0262-9d853afe1c',
    'mmlb-0153-decc42fdfd', 'mmlb-0027-5a35d9def9', 'mmlb-0623-999b90a11f',
}

EXPLICIT_CORRECTIONS = {
    'mmlb-0811-75d78665f9': [2, 12],  # mixed within one QA
    'mmlb-0786-5daf1bc126': [3, 4],   # raw pages point to map; itinerary is here
    'mmlb-0621-77d250ea80': [4],      # second raw page is unrelated
}

EXCLUDED = {
    'mmlb-0275-da31714393': ('ambiguous', 'Evidence could not be reliably mapped from the image-only slide deck.'),
    'mmlb-0278-378d40f0af': ('ambiguous', 'One of the two required facts could not be reliably mapped.'),
    'mmlb-0848-bf2dcc22af': ('invalid_missing', 'The supplied PDF contains unrelated marketing slides, not the annotated emissions evidence.'),
    'mmlb-0852-975a04ad78': ('invalid_missing', 'The supplied PDF contains unrelated marketing slides, not the annotated emissions evidence.'),
    'mmlb-0851-cf5bedfa48': ('invalid_missing', 'The supplied PDF contains unrelated marketing slides, not the annotated emissions evidence.'),
    'mmlb-0850-547aa6a932': ('invalid_missing', 'The supplied PDF contains unrelated marketing slides, not the annotated emissions evidence.'),
    'mmlb-0854-24c477300c': ('invalid_missing', 'The supplied PDF contains unrelated marketing slides, not the annotated emissions evidence.'),
    'mmlb-0853-e59558c7cf': ('invalid_missing', 'The supplied PDF contains unrelated marketing slides, not the annotated emissions evidence.'),
    'mmlb-0793-802d85c5d9': ('invalid_missing', 'Raw page 310 is outside the 40-page PDF snapshot.'),
    'mmlb-0787-040fa13f29': ('invalid_missing', 'Raw pages 289-290 are outside the 40-page PDF snapshot.'),
    'mmlb-0791-50b4edc048': ('invalid_missing', 'Raw pages 317-318 are outside the 40-page PDF snapshot.'),
    'mmlb-0790-cd93e680ba': ('invalid_missing', 'Reserve raw page 288 is outside the 40-page PDF snapshot.'),
}

