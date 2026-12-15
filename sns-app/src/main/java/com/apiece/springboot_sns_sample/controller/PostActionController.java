package com.apiece.springboot_sns_sample.controller;

import com.apiece.springboot_sns_sample.config.auth.AuthUser;
import com.apiece.springboot_sns_sample.controller.dto.PostActionRequest;
import com.apiece.springboot_sns_sample.domain.recommend.PostActionRepository;
import com.apiece.springboot_sns_sample.domain.user.User;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequiredArgsConstructor
public class PostActionController {
    private final PostActionRepository postActionRepository;

    @PostMapping("/api/v1/recommend/actions")
    public ResponseEntity<Void> create(@AuthUser User user, @RequestBody PostActionRequest request) {
        postActionRepository.record(request.eventId(), request.action(), user.getId(), request.postId());
        return ResponseEntity.noContent().build();
    }
}
