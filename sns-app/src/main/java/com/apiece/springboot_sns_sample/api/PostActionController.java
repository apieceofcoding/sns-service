package com.apiece.springboot_sns_sample.api;

import com.apiece.springboot_sns_sample.api.postaction.PostActionRequest;
import com.apiece.springboot_sns_sample.config.auth.AuthUser;
import com.apiece.springboot_sns_sample.domain.postaction.PostActionService;
import com.apiece.springboot_sns_sample.domain.user.User;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequiredArgsConstructor
public class PostActionController {

    private final PostActionService postActionService;

    @PostMapping("/api/v1/post_actions")
    public ResponseEntity<Void> create(@AuthUser User user, @RequestBody PostActionRequest request) {
        postActionService.record(user.getId(), request.postId(), request.action());
        return ResponseEntity.noContent().build();
    }
}
